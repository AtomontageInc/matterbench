# Paired source preparation on Signal Rock

This is a local exploratory plan written before generating the following six outputs. No external registration, live hosting or paid inference. The question is whether a small code model can produce a parseable source file for each advertised target from short technical instructions. Any difference can reflect language training, prompt length, syntax, tokenization and API familiarity. No conclusion about either engine follows from this test.

## Fixed design

Use the practical track and [Signal Rock 1.0.0](../tasks/signal.json). Use the same user request, [common instructions](../matterbench/guides/practical.md), model, generation process, context limit and resource budget. The [Lua](../matterbench/guides/virtualmatter.md) and [JavaScript](../matterbench/guides/raw.md) technical guides differ. No examples from the authored controls, controlled kit, reference assets or previous outputs enter the request. The short Lua guide contains an example voxel edit. The JavaScript guide includes the import statement.

Generate one World.lua and one main.js per seed for 401, 402 and 403. Shuffle all six trials using the runner's default procedure. Use Qwen2.5-Coder 1.5B Instruct Q4_K_M with the [pinned digest](../matterbench/guides/weights.json), four CPU threads, 8,192-token context, 1,400 output-token limit, temperature 0.45, one generation per trial and 180 seconds including measurement. Strip a single enclosing code fence only as specified in the [generation adapter](../matterbench/offline.py). Record every call, rendering attempt, error, timeout and missing observation. No replacement samples or repairs.

```sh
python scripts/build_worker.py
python scripts/fetch_model.py qwen-1.5b
matterbench compare --task signal --environments threejs,virtualmatter --model qwen-1.5b --track practical --workflow direct --vm-source-only --trials 3 --seed 401 --max-time 180
```

## Interpretation

- **Primary observation.** Record syntax accepted, rejected or unknown for each emitted file. Use the same isolated worker image for Lua 5.4 syntax checking with `luac5.4 -p -` and JavaScript module syntax checking with `node --input-type=module --check -`. List per-seed results, accepted counts out of all allocations, any missing data and generation times from the model-call logs separately from total trial time. Inspect source for concrete misunderstandings. Do not equate parseability with valid SDK usage. Empty text can parse.
- **Virtual Matter.** The `--vm-source-only` flag allows local generation and parsing. It never executes Lua or starts an editor. A valid parse leaves runtime, behavior, hosting and completion unmeasured. An invalid parse records a build error before any hosted operation. No automatic functional failures or passes from either result.
- **Three.js.** The browser additionally attempts to initialize and capture JavaScript files that parse. This one-sided diagnostic cannot support timing or runtime comparisons with Virtual Matter. The supplied HTML has no scene or input code. Do not count liveness as functional success.
- **Reporting.** Retain both members of every pair. Use the observed parser versions and separate missing results from rejections. Six small samples cannot rank targets. The source archive stores reviewed model output as inert text. Inspect it without execution. The standard ZIP audit only replays controlled scene data.

