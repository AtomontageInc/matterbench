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
- **max_context_tokens** and **max_output_tokens** record configured limits when known. In the object pilot, **token_limit_source** identifies the limits reported by the model service. These are nominal maxima. Neither value was independently imposed or stress-tested. Registration 03 sets a wall clock and no independent token caps. Missing limits remain null. **output_tokens** is measured usage, including only reconciled increments for continued requests.
- **object_count** counts requested target objects. Whole scenes have no declared fixed total. **source_bytes** is the byte size of the submitted custom source at the recorded request. It excludes dependencies and built bundles. It is distinct from the number of bytes edited.
- **scaffold_mode** distinguishes an existing project with example code (scaffold) from an empty scene with libraries (coldstart). The Virtual Matter starter contains examples. The Three.js starter has only the dependency manifests and installed packages. The starting files are confounded with environment in these comparisons.
- **condition_id** distinguishes the original inputs, the [indexed documentation](indexed/DESIGN.md) and its capture-matched control. Three.js has the same comparison label as its Virtual Matter counterpart. The **skill_available** flag applies to one creator only. **skill_reads** counts successful calls, including index lookups.
- The [trial builder](families.py) joins the original evidence without editing it. Newly reviewed scene observations carry the same fields under dimensions. Other reviewed, versioned studies can supply rows in [family-trials.json](family-trials.json). Each links to evidence, the source prompt and the registered comparison. Check images and permissions before publication.

## How many trials have reached their last request?

Run `python3 -I phase2/families.py --progress` to count the published records against the [registered allocation](registration-voxel/protocol.json). The same counts appear in the [scene comparison](https://bench.virtualmatter.ai/phase2/benchmarks/scene/) and the `scene_progress` section of the download. Each of the 18 creations contributes one initial request. The six towns each have nine further requests, giving 72 in all. A world reaches the end of its sequence even if it fails a check. Remaining requests include work in progress and records awaiting review. Counts exclude the calibration, earlier registrations and controlled object trials.

## Indexed guides and original documentation

The [guide lookup history](https://bench.virtualmatter.ai/phase2/benchmarks/scene/#guide-use) shows each published Virtual Matter request with access to the indexed guides. The corresponding entry in `scene_requests` includes `guide_log`. Each event has a topic, seconds from the start of the request, the recorded tool duration in seconds and a flag indicating whether the tool returned the material. The raw `result.json` retains these under `amendment.skill_reads`. An empty list means no calls. When the creator lacked the tool, `guide_log` is absent. The creation totals count successful calls to the index as well as guides. Repeated calls and errors remain visible. A returned guide does not establish that the agent followed it.

E05 has access to the same guides. Its continuing town has no matched control using the same capture timing. Its calls appear separately from the documentation comparison below.

Run `python3 -I phase2/families.py --documentation` for the two Virtual Matter comparisons from the [registered extension](indexed/DESIGN.md). Check V02 against V03 and L03 against L02. The primary outcome for each scheduled trial is whether it verified all applicable requirements. The report lists each published outcome in `all_verified`. An unpublished result is absent from that mapping. No change in check count or start interval is calculated until both records are present.

The signed difference counts verified checks with the indexed guides minus those verified with the original project documentation. Both trials use the same capture waits. Each cell has one scheduled creation, so the counts cannot separate documentation effects from variation across sessions. The earlier capture rules, Three.js trials and the E05 town stay outside this comparison. Times are Unix seconds in UTC. The per-trial budget sums the allowances of the issued requests. The [download](https://bench.virtualmatter.ai/phase2/benchmarks/data.json) keeps the per-request rows as well.

## Test coverage and plans

```sh
python3 -I phase2/families.py > /tmp/mb-family-records.json
python3 -I phase2/families.py --coverage
python3 -I phase2/families.py --coverage --family photo --contexts 1000000
python3 -I phase2/families.py --plan gpt-6.3-astra --family object
python3 -I phase2/families.py --plan gpt-6.3-astra --contexts 32768 65536 131072 262144
```

The default plan enumerates pi, Claude Code, DeepSeek harness and a direct Python baseline at three context limits and two starting conditions. That gives 24 requested configurations per model per family. The planning command neither authenticates nor launches a model. Each cell needs a compatible endpoint, a verified enforceable context window and output allowance, and approved resources. A scheduled cell is distinct from an executed trial. The registered Codex comparison has a separate budget.

The coverage report groups published trials by family and model. It matches the harness, context limit and starting condition exactly. The report lists trial IDs for each match, missing settings and trials outside the selected settings. An unfinished trial counts as observed. A completed trial can contain a failed result. Repeated trials do not fill additional configurations. Models without any trial in a given family can be enumerated separately with `--plan`.

Codex has no recorded context limit for the registered scenes. The Claude Code pilot reports a context window of 1,000,000 tokens. Neither result establishes performance at 32,768, 65,536 or 131,072 tokens. Selecting 1,000,000 in the second command finds the two photo settings. It cannot establish how much of the available window the model used.

## Reading the controlled object pilot

[Objects 01](objects/PROTOCOL.md) used the same Three.js player for eight trials, two per task. The [input hashes](objects/inputs.json) were recorded locally before collection. The protocol and results first appeared together in the public repository. This exploratory pilot used Claude Code 2.1.282 with the Sonnet selector, resolving to claude-sonnet-5. The 180-second ceiling applied to each response. These trials sit outside the context-window plan and the registered full-world comparison.

The creator supplied only a part list. A scaffold provided a replaceable block or the gate to edit. Otherwise the object started empty. On an edit the next call received the previous source and the new request. The player supplies the controls. Blank or malformed responses count as attempted failures. Nine requests ran. Six loaded. Three more requests depended on missing input and did not run. We reproduced the raw text from each response before excluding private provider logs. The signed-out browser and model checks for full scenes are separate.

Run `python3 -I phase2/objects/report.py` in the project environment to check prompts, outputs, coordinates, control traces, scores, image measurements, publication files and trial rows. The [evidence index](objects/sha256.txt) includes only reviewed files. No provider is needed. A single correct response cannot tell us whether the chosen harness or starter is better. The two incomplete bench sequences provide no completed-trial estimate. The first seat has visible gaps and the requested overall size, but three short boards fail the grader’s long-board filter. Read the [bench record](objects/results/iteration-1/summary.json) before interpreting those misses.

## Preference votes

The site presents two completed overview images twice, in reversed order. Each trial ID links to a fixed brief, render, version and condition. Enter a pseudonymous reviewer code. The resulting file stays on the reviewer's device. Before adding a reviewed vote to [family-votes.json](family-votes.json), confirm provenance, unique reviewer identity, permission and independence. Keep invalid and uncertain answers in the reviewed record with exclusions reported separately. Use the local command below to check one or more files without publishing them.

```sh
python3 -I phase2/families.py --check-votes "$VOTE_FILE"
```

The [preference rule](../METHODOLOGY.md) gives one decision for consistent reversed answers, including a tie. Each matched pool starts at 1,500 with K = 24. Expected score is 1 / (1 + 10^((opponent − self)/400)). The update adds 24 times the difference between observed and expected score. A tie is 0.5. File order matters. An independent comparison of two worlds cannot decide whether a later revision improved the same town. That [separate review](PREFERENCES.md) retains its own ballots.
