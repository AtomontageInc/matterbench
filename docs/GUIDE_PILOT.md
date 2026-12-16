# Technical example experiment

## Why this test

The first incremental pilot's three Signal Rock outputs reproduced the same two commands from the example in the technical guide. Each supplied a wall and lamp. None delivered the requested functional behaviors. The source of that observation was [the first pilot](../examples/exp-2939462d9b64-001.zip) at `c2f8fec`.

## Follow-up plan

This follow-up was designed after observing that outcome. Its protocol is committed before the six new calls. It is an exploratory documentary comparison on the same three seeds. The three new baseline runs are replications of the first pilot conditions. Treat them as paired repeats, never as six independent baseline seeds.

Hold the task, model and weights, edit grammar and toolkit, decoding settings, turn count, input route, host and budget fixed. Repeat each seed 191, 192 and 193 with and without the example clause in the system message. Randomize all six jobs together. The registered [documentation patch](../matterbench/guides/variants.json) removes one clause. This also shortens the prompt. Any effect covers both its content and its token count.

```sh
matterbench compare --task signal --environment threejs --model qwen-local --workflow edits --documentation base,no-example --trials 3 --seed 191 --max-time 120
```

Keep all six outcomes including incomplete calls. No corrections, retries or replacements. Count exact semantic copies by JSON equality of the returned list to `[["wall",7,0,4,3,2,0.2,"ivory"],["lamp",7,2,4]]` after removal of CLI delimiters. Also report build, render and each criterion, number of commands and wall seconds. Equality of JSON ignores whitespace. Do not equate novelty with a successful world. Report observed counts. This design cannot establish effects for other tasks, models, development environments or example styles.
