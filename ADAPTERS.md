# Adapter contracts

## Choose a comparison axis

```sh
matterbench compare --suite smoke --environments threejs,virtualmatter --model fixture
matterbench compare --task signal --environment threejs --models fixture,fixture-static
matterbench compare --task signal --environment threejs --model fixture-static --workflows direct,repair
matterbench run --task signal --variant sdk-a --dry-run
```

These are engineering checks. A scientific comparison requires a fixed agent, matched resources, blinded measurement where applicable and multiple independent repetitions. Keep the technical guides and starter assets visible. Full preflight plans are available as JSON through `--dry-run`.

## Generation

| Option | Execution | Constraints |
|---|---|---|
| `fixture` | Deterministic Python control emits bounded worlds, or a hand-authored smoke module / Lua script | No inference. Only the controlled Three.js kit covers all five starter tasks. |
| `fixture-static` | Removes the beam. A repair request restores the complete control | Intentional synthetic defect and scripted recovery. |
| `qwen-local`, `qwen-1.5b`, `qwen3-4b`, `smollm2-1.7b` | `llama-completion` with pinned weights, ChatML framing, 4 threads, CPU only, 1,400 output cap, temperature 0.45 | Text only. Actual local energy and dollar cost are unmeasured. Use the exact release, CPU and seed when investigating drift. |
| `qwen3-4b-long` | Same weight hash and sampling settings as `qwen3-4b`, with a 4,096-token output cap | Used in the [farm source study](docs/FARM_PROTOCOL.md). |
| `openai`, `anthropic` or custom aliases | [OpenAI Chat Completions](https://developers.openai.com/api/reference/resources/chat) or [Anthropic Messages](https://platform.claude.com/docs/en/api/messages) over HTTPS | Disabled until the operator supplies identifiers, reviewed tariffs, credentials, explicit caps and consent. Tested with simulated responses only. |

The default context for local models is 8,192 tokens. Assembly uses 16,384 tokens on Qwen and 8,192 on SmolLM2. Set `--local-context 8192` to hold the window constant, as in the [model family study](docs/FAMILY_PROTOCOL.md). The runner rejects incompatible overrides. A shared limit can still yield different source lengths across tokenizers. `MB_WEIGHTS_DIR` selects a common location for downloading and reading model files. The [manifest](matterbench/guides/weights.json) records the distributor, revision and byte size for each file.

In the direct, structured, repair and visual workflows the source agent asks for complete replacement source. The controller handles writes and tests. The model sees only the technical guide, requests to date, previous source and any authorized feedback. No interactive shell or MCP credentials are given to it. `direct` uses one generation per turn. `repair` can add one revision after build, runtime, render or behavioral failure. `visual` also revises rendered output with two screenshots when available. Choose a vision-capable API model. `structured` applies [a published GBNF grammar](matterbench/guides/world.gbnf) with the offline model. This constrained subset limits a world to 18 parts and excludes optional cameras, custom instructions and rail routes. It is an intervention, not a pure decoding speed comparison. Externally requested specialist agents, toolkits and reference-assisted workflows are extension points.

### Incremental editing and guide variants

The controlled Three.js `edits` workflow lets any pinned local model change a persistent scene with [up to twelve operations per turn](matterbench/guides/edits.md). A [grammar](matterbench/guides/edits.gbnf) constrains commands and a [task-independent interpreter](matterbench/edits.py) validates batches atomically. Selection and placement come from the model. Colors, fixed marker sizes, movement, collision, train behavior, cooperative mechanics, lighting and rendering come from the kit. There is no starting ground, beam, town, train or puzzle. Limits include eight beams in the whole scene. The pilot guide omitted that limit. The `limits` variant spells it out so the omission can be studied.

Every call includes previously issued requests, the technical routes issued to date and the last accepted scene. After a rejected transaction the next turn also receives the error. A rejected batch cannot alter the accepted scene. Its failed snapshot is an inert wrapper around the rejected commands. That turn has no validated behavior. Model output volume counts the commands. The resulting world is separately recorded and can be reconstructed from them. Technical documentation and the tool and grammar hashes are stored with each job. See the [pilot](docs/EDIT_PILOT.md).

A comma-separated `--documentation` axis crosses other factors. `base` uses the full default guide. [Registered changes](matterbench/guides/variants.json) are local, exact text substitutions scoped to a workflow, environment and track. An incompatible or ambiguous change is rejected. Each cell has the same user-facing prompt. The `limits` and `no-example` variants apply to the edits workflow. The [assembly workflow](matterbench/guides/assembly.md) allows up to 40 operations per batch and adds reusable objects such as cabins and boats. Its `axes` variant adds a [coordinate clarification](docs/AXES_PROTOCOL.md). The [field study](docs/FIELD_PROTOCOL.md) measures the combined changes in toolkit, instructions, command cap and context window. The [example-clause comparison](docs/GUIDE_PILOT.md) and [model comparison](docs/MODEL_PILOT.md) are exploratory. Use `python scripts/fetch_model.py qwen-local` and `python scripts/fetch_model.py qwen-1.5b` to install the public models in `.cache/`. The [pinned weight inventory](matterbench/guides/weights.json) and model configuration must agree.

```sh
matterbench compare --task signal --environment threejs --model qwen-local --workflow edits --documentation base,no-example --trials 3 --seed 191 --max-time 120 --dry-run
matterbench compare --task evolving --environment threejs --model qwen-local --workflow edits --documentation base,limits --trials 3 --seed 201 --max-time 900 --dry-run
```

### Configure hosted models

Copy `models.json` into an ignored directory. Choose a versioned ID for a compatible provider endpoint and add a local alias by duplicating its entry. Never put secrets in that file. Use `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` in the process environment. Set `pricing_date`, the maximum possible billed context in `max_input`, a supported completion cap in `max_output`, and the highest relevant USD rates per million input, cached and generated tokens. Use the normal input rate for caching if no discount is verified. Record the pricing source with the experiment. Check the [OpenAI](https://openai.com/api/pricing/) or [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing) price table for the exact ID before each study. A context ceiling chosen below the supported context can invalidate the reservation. Account for image and reasoning tokens, cache write premiums, service tiers and variable rates. Do not use this estimator for tools billed separately.

```sh
mkdir -p private
cp -n models.json private/models.json
matterbench run --task signal --model openai --models-file private/models.json --max-time 120 --max-cost 1 --experiment-cost 1 --dry-run
```

For an approved experiment only, replace `--dry-run` with `--allow-paid`. With the example flags each request must fit the remaining one-dollar ceiling. A high-rate model can be blocked even for a short request. The trial uses the smaller of the task cap and the CLI cap. CLI time explicitly overrides the task clock. An experiment cap covers all cells in that invocation. Do not reuse the generator budget for visual judging. No experiments in this release used these paid adapters.

## Three.js

- **Controlled.** [The technical guide](matterbench/guides/threejs.md) defines a small geometry and interaction language, bounded by `world.validate`. `viewer/scene.js` supplies rendering and `viewer/player.js` supplies camera, movement, collision, light toggling, train motion, replicated pickups and HUD. These features are explicitly supplied leverage. Generated worlds select, configure and arrange them. The viewer imports the locked Three.js dependency. Models never write viewer files. [Fixed routes](matterbench/guides/routes.json) go only to controlled trials and only when their turn arrives.
- **Practical.** [The raw module contract](matterbench/guides/raw.md) supplies a blank document and Three.js. Docker runs `main.js` from standard input with no mounts, provider environment, network or host browser profile. A second screenshot follows W and E. No first-person camera is guaranteed. Only liveness is graded and task evidence remains pending. Static exports can include reviewed source as inert text. Reviewed code previews display escaped text. The gallery never executes a submitted JavaScript module. See [isolation and disk requirements](SECURITY.md).

### Source preparation on two targets

The [first paired pilot](docs/SOURCE_PILOT.md) and [documentation comparisons](docs/SOURCE_GUIDE_PILOT.md) use the practical track. Each is a single direct generation per trial on the one-turn task with a pinned local model. The isolated worker checks source with `luac5.4 -p -` or `node --input-type=module --check -`. Only a parseable JavaScript module enters the browser. For this worker version the practical JavaScript build flag records syntax acceptance and runtime records browser errors. Archived observations from the earlier authored control combined those two gates. The [custom camera setups](docs/CONTROLS_REPLAY.md) apply only to a separate replay.

When Virtual Matter is included, `--vm-source-only` permits local Lua generation and parsing without an editor. The flag is mutually exclusive with `--vm-test`. It forbids paid execution, multi-turn tasks, other model providers and repair workflows. The model receives the normal target guide. The job records `parse_lua` as the available check. Parser rejection yields a build error. Acceptance yields a blocked run with no engine claim. No source-only job can earn gameplay points. Re-evaluation repeats the isolated parse. Without either VM option, model inference for the unavailable editor remains disabled.

The `lifecycle` variant of the Lua guide changes the callback instructions. The `core` variant of the JavaScript guide constrains imports. These variants apply only to direct practical jobs on the appropriate environment. [Results and conditions](docs/SOURCE_RESULTS.md) include all failures.

## Virtual Matter

Read [the onboarding audit](docs/ONBOARDING.md) and [public developer documentation](https://virtualmatter.ai/developers). The CLI contract was inspected at 0.6.8 and installed authentication checked read-only. Reproduce the optional preflight from a fresh Node 22 installation on a machine where CLI installation is intended.

```sh
npm install --prefix .cache/vm --ignore-scripts virtualmatter@0.6.8
export PATH="$PWD/.cache/vm/node_modules/.bin:$PATH"
virtualmatter --version
virtualmatter make --help
virtualmatter run-lua --help
virtualmatter screenshot --help
python scripts/mcp_inventory.py
matterbench doctor --auth
matterbench run --task signal --environment virtualmatter
```

Without an isolated service, the last command stores the [Lua control](matterbench/guides/control.lua), optionally checks syntax with `luac -p`, and records a block. Parser acceptance is neither engine execution nor proof of compatibility with Lua 5.4. The control demonstrates initialization and an intended moving part. Player input remains unsupported. A hosted model is never dispatched for a blocked editor.

For an offline check of actual CLI parsing after public package installation, run `python scripts/cleanroom_vm.py --simulate-services --log private/cli-simulation.json`. The identity, API, mirror contents, engine and screenshot data are synthetic. A Node preloader substitutes Fetch responses and disables socket connections during the adapter test. The CLI itself parses arguments, handles the mirror, pushes, runs its reload checks and writes the test images. The fixture cannot test actual Lua behavior, rendering or authentication.

**Test infrastructure only.** An operator must designate a nonproduction HTTPS `VIRTUALMATTER_API_BASE`, a fresh absolute `VIRTUALMATTER_CONFIG_DIR` and the appropriate `VIRTUALMATTER_OIDC_DISCOVERY` for the tenant. Confirm the installed CLI honors those settings and the token cannot reach production or paid services. Authenticate that profile with `virtualmatter login`. Verify `whoami`. Confirm a retention and cleanup plan. The opt-in flag is `--vm-test`. There is no automatic production fallback under the inspected CLI. This repository does not provision an isolated endpoint. The adapter rejects known production defaults but cannot verify the ownership of a custom domain.

With explicit opt-in, `VM.start` calls whoami and make once, records private editor metadata, queries the engine version and keeps a temporary mirror for the trial. Automatic device login is disabled in the benchmark subprocess. The parser accepts a single JSON record with or without the two recognized mirror-progress lines. It verifies the returned framing ID against the progress prefix when present and checks the mirror before every operation. It pushes only World.lua and checks the named acknowledgement. After an actual change it waits for the [CLI reload check](https://virtualmatter.ai/AGENTS.md) before attempting attachment. It uses the [asset attachment script](matterbench/guides/attach.lua), captures three specified views and checks the error buffer. No forced conflict resolution or publish action occurs. A command with unknown engine outcome terminates the trial. The local mirror is discarded. The remote editor may remain and can incur service costs. A platform owner must retire it. The CLI itself may perform internal read retries.

## Extend responsibly

Add a small adapter in `adapters.py`, an immutable guide and an environment ID. Define exactly which files, template and trusted tools are supplied, which permissions are needed, how version and guest readiness are verified and how to destroy state. Return build, runtime, connection, render, errors, traces and any externally observed probes. Expired authentication, uncertain execution and missing observability need distinct outcomes. Add a positive control, a realistic negative control, failure-injection tests and a credential-free installation path. Godot, Unity and Babylon.js remain open for independent implementations.
