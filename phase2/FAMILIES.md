# Reading the benchmark tables

The [scene results](https://bench.virtualmatter.ai/phase2/benchmarks/scene/) compare the playable creations from registration 03. A trial follows one project and one creator conversation. Three.js and Virtual Matter are two separate trials on the same brief. A town can have ten saved requests. The [download](https://bench.virtualmatter.ai/phase2/benchmarks/data.json) contains both trial rows and the request history, with links to the original evidence.

## What each chart measures

| Family | Numerator | Denominator |
|---|---|---|
| One-shot small object | Checks passed on one object | Checks due on that object. The overall pass rate counts fully passing objects among scored objects. |
| Iterated small object | Previously verified features still working | Previously verified features due for another check |
| Iterated scene | Verified functional checks at the latest request | Applicable functional checks including construction and touch |
| Photo matching | Reference features matched by the output | Features specified before the creation |
| Diff / instruction following | Requested changes applied | Applied, unchanged and failed changes |

The main chart includes unfinished projects with their progress marked. Axis charts use completed trials and separate tasks, tools, setups and environments. Bars add the counts of checks within a cell. The sample size is the number of trials. An empty denominator has no percentage. A task specification or an absent attempt never contributes a zero. The [calibration](calibration/) and old E01 and E02 town studies retain their own rules. The [archive](../examples/trials.csv) includes authored Underground Railway and Cooperative Treasure Island controls. The scene charts exclude them.

## Trial fields

- **model_id** identifies the model. **harness_id** identifies the software driving it. Codex is recorded separately from GPT-6.3 Astra. **harness_version** retains the registered CLI version.
- **max_context_tokens** and **max_output_tokens** refer to configured limits. Registration 03 sets a wall clock and no independent token caps. Missing limits remain null. **output_tokens** is measured usage, including only reconciled increments for continued requests.
- **object_count** counts requested target objects. Whole scenes have no declared fixed total. **source_bytes** is the byte size of the submitted custom source at the recorded request. It excludes dependencies and built bundles. It is distinct from the number of bytes edited.
- **scaffold_mode** distinguishes an existing project with example code (scaffold) from an empty scene with libraries (coldstart). The Virtual Matter starter contains examples. The Three.js starter has only the dependency manifests and installed packages. The starting files are confounded with environment in these comparisons.
- **condition_id** distinguishes the original inputs, the [indexed documentation](indexed/DESIGN.md) and its capture-matched control. Three.js has the same comparison label as its Virtual Matter counterpart. The **skill_available** flag applies to one creator only. **skill_reads** counts successful calls, including index lookups.
- The [trial builder](families.py) joins the original evidence without editing it. Newly reviewed scene observations carry the same fields under dimensions. Other reviewed, versioned studies can supply rows in [family-trials.json](family-trials.json). Each links to evidence, the source prompt and the registered comparison. Check images and permissions before publication.

## Test coverage and plans

```sh
python3 -I phase2/families.py > /tmp/mb-family-records.json
python3 -I phase2/families.py --plan gpt-6.3-astra --family object
python3 -I phase2/families.py --plan gpt-6.3-astra --contexts 32768 65536 131072 262144
```

The default plan enumerates pi, Claude Code, DeepSeek harness and a direct Python baseline at three context limits and two starting conditions. That gives 24 requested configurations per model per family. The planning command neither authenticates nor launches a model. Each cell needs a compatible endpoint, a verified enforceable context window and output allowance, and approved resources. A scheduled cell is distinct from an executed trial. The registered Codex comparison has a separate budget.

## Preference votes

The site presents two completed overview images twice, in reversed order. Each trial ID links to a fixed brief, render, version and condition. Enter a pseudonymous reviewer code. The resulting file stays on the reviewer's device. Before adding a reviewed vote to [family-votes.json](family-votes.json), confirm provenance, unique reviewer identity, permission and independence. Keep invalid and uncertain answers in the reviewed record with exclusions reported separately. Use the local command below to check one or more files without publishing them.

```sh
python3 -I phase2/families.py --check-votes "$VOTE_FILE"
```

The [preference rule](../METHODOLOGY.md) gives one decision for consistent reversed answers, including a tie. Each matched pool starts at 1,500 with K = 24. Expected score is 1 / (1 + 10^((opponent − self)/400)). The update adds 24 times the difference between observed and expected score. A tie is 0.5. File order matters. An independent comparison of two worlds cannot decide whether a later revision improved the same town. That [separate review](PREFERENCES.md) retains its own ballots.
