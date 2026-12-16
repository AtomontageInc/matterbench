# Does the toolkit result depend on the model family?

## Motivation and limits

Our [field design](FIELD_PROTOCOL.md) uses three Qwen variants. Its models share a lineage. A repeated pattern in that group may be specific to the family, task or tool design. This separate, sponsor-run follow-up compares a Qwen coding model with a similarly sized general model on Signal Rock. We chose the task, new family and model size after the first four field blocks and during the fifth. We fixed the new plan and analysis before these fresh calls. This is exploratory. There is no independent registration or hidden test.

## Conditions

Use Qwen2.5-Coder 1.5B Instruct and SmolLM2 1.7B Instruct. The [Qwen checkpoint](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF) and [SmolLM2 checkpoint](https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct-GGUF) are both publisher-distributed Q4_K_M files. The [weight manifest](../matterbench/guides/weights.json) fixes the immutable revision, byte size and SHA-256 for each file. Both accept the same system and user message format with a generation prefix. The [SmolLM2 tokenizer](https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct/blob/main/tokenizer_config.json) specifies 8,192 tokens.

Use the same 8,192-token context in every condition, including assembly. This is smaller than the assembly window in the field study. Do not pool their estimates. Use one fresh process per trial and no repairs, no camera feedback, no network and no previous source. Use four CPU threads and no GPU offload, temperature 0.45, at most 1,400 generated tokens and at most 600 seconds. The models differ in size, training, specialization and tokenizer. Equal token limits need not produce equal source length.

Each model gets the [same Signal Rock brief](../tasks/signal.json) and technical route with each interface.

- Primitive edits use the [12-command guide](../matterbench/guides/edits.md) with its [example omitted](../matterbench/guides/variants.json).
- Assembly uses the [40-command guide](../matterbench/guides/assembly.md) unchanged. It has preset structures, a different grammar and more detail about the beam test. We do not add the coordinate clarification.

Both kits provide a renderer, camera and working interaction code. Models decide which geometry to place and which features to enable. This test compares the combined kit and instructions. It cannot isolate the effect of a specific command or measure how well either model can write an engine from scratch.

## Fixed sample

The [study plan](family-plan.json) lists 40 fresh trials. Each seed from 901 through 910 occurs once per model and kit. Run the primitive kit for seeds 901–905, then assembly for those seeds, then assembly for seeds 906–910 and finally the primitive kit for the latter seeds. Each block shuffles its ten jobs using its first seed. This balances earlier and later positions. Reuse an allocation on infrastructure interruption and keep all incomplete attempts. Never resample a rejection, error or timeout. Equal seeds pair conditions for inspection. They do not guarantee equivalent samples.

## Analysis

Use all ten scheduled seeds per cell. The main measure is simultaneous verification of walking, rotating the amber beacon and switching it off and on. A build or runtime failure cannot establish any of these actions. Unobserved actions remain explicit. Show three individual pass, fail and unknown counts per cell, distinct final source hashes, render coverage, time and input and output tokens. Report descriptive 95% Wilson intervals for the all-three counts. Shared tasks, seeds and repeated replies make these intervals an incomplete description of uncertainty.

Within each model, report both kits verified, primitive only, assembly only and neither. Show assembly minus primitive in percentage points. Show the difference in those two changes, SmolLM2 minus Qwen, as a descriptive contrast. If neither condition solves the task, compare the predeclared action counts with the same denominators and keep the all-three result visible. No significance tests, combined platform scores, claims of equivalence or selection of a winning model.

## Reproduction

Use the [setup guide](../README.md) with llama.cpp installed. No hosted service or Docker image is required. In a fresh checkout the first two commands only inspect the schedule.

```sh
uv run python scripts/family_pilot.py
uv run python scripts/family_pilot.py --json
uv run python scripts/fetch_model.py qwen-1.5b
uv run python scripts/fetch_model.py smollm2-1.7b
uv run python scripts/family_pilot.py --execute
```

The frozen sampling download and the current reporting code serve different purposes. Keep any replication separate from the public archive. Hardware, software versions and model sampling can affect timings and generated worlds.
