# Virtual Matter comparison record

25 December 2026 · [Website](https://bench.virtualmatter.ai/) · [Model trials](../website/bench/data/models.json) · [Earlier worlds](../website/bench/data/worlds.csv) · [Verification](../website/README.md)

## Models on Virtual Matter 80

The [Models tab](https://bench.virtualmatter.ai/model/) groups attempts by brief. Choose any two of Astra, Opus, Sonnet, Fable and NemoChonk-Nano. The original Qwen results remain in the data. Each new world used a separate hosted test editor, a new workspace and one timed conversation. The Lighthouse and Fishing Village prompts match L02 and V03 after replacing one UTC start and end window. The door-knocker request and nine starter files match Astra’s original. No grading feedback went to the creators. The time limit was 30 minutes per world and 35 minutes for the knocker. Each 35° follow-up required a passing 60° result and a successful negative control.

| Model | Coding tools | Reasoning setting |
| --- | --- | --- |
| GPT-6.3 Astra | Codex CLI 0.178.0 for worlds and 0.180.0 for the original knocker | High for worlds, extra high for the knocker |
| Claude Opus 5.6 | Claude Code 2.1.357 | High for worlds, extra high for the knocker |
| Claude Sonnet 5.6 | Claude Code 2.1.357 | High for worlds, extra high for the knocker |
| Claude Fable 5.2 | Claude Code 2.1.357 | High for worlds, extra high for the knocker |
| NemoChonk-Nano | Team service, MatterBench tool loop | Fixed |
| Qwen3 4B Instruct-2507 (earlier trials) | Local llama.cpp b12774, Q4_K_M weights | Fixed |

Claude Code and Qwen had the same workspace operations and project tools. Astra used the registered shell interface and the same nine Virtual Matter project methods as in its earlier worlds. Qwen could read tool responses as text only. Its local loop allowed one structured action per round, up to 160 rounds, with a 24,576-token context and at most 6,144 generated tokens per round. It used temperature 0.45, top-p 0.9, top-k 40 and seed 19 plus the round index. Earlier action pairs could leave the context. Model choice, tool orchestration, context, vision and throughput all affect these observations.

The [Opus and Sonnet pair](https://bench.virtualmatter.ai/model/?pair=opus-sonnet) used the same Claude Code binary, project methods, session budget and effort for each task. Sonnet used separate North American and Asian editors for Lighthouse and Fishing Village. The original projects ran in Europe. The runs overlapped and could compete for resources. Region, server timing and model behavior can affect how much work fits in the time window.

The original eight world attempts shared 573 Lua and Markdown files. The host assigned 80.0.21948 to the Opus Lighthouse and both Sonnet worlds, and 80.0.21965 to the other five. Both builds exposed the same 49 sampled tools. Engine changes include the initial scene and rendering. The first captured image can show the untouched starter project. In-game arrival and overview frames come from the player after at least two seconds at rest. Each author chose the camera poses. Play links open the current hosted projects.

The host updated Saltwind Cove to 80.0.21965 before guest review. The version check caught the change before any reviewer input. We kept both versions in the record and checked the same saved world. The files, object inventory and voxel tools matched. All 152 probes returned the same hit or miss. The [first set of repeated probes](../website/bench/data/sonnet-village-recheck-landmarks-0.csv) showed shifts of at most 0.36 mm in the positions on 24 boat samples. The other 128 results matched exactly. The editor views show the creation patch and the player views show the later patch.

The [starter captures](../website/bench/data/starter-80.csv) cover three fresh editors on 80.0.21965. Each already held an avatar, a block and an item model. New volume counts exclude matching names and dimensions. Architecture can be written directly into editable terrain. We inspect both active objects and the actual locations of generated walls, roofs and other landmarks.

The provider refused Fable’s initial knocker request for quota before inference. Claude Code recorded zero model tokens and zero tool calls. The two world projects had no creator sessions. The original [access failure](../website/bench/data/models.json) carries no score.

On 24 December a [separate Fable 5.2 follow-up](../website/bench/data/fable.json) completed all three briefs in parallel. Each used a fresh conversation and workspace. [Sonnet and Fable](https://bench.virtualmatter.ai/model/?pair=sonnet-fable) shared the same Claude Code binary, project methods, time budgets, effort and hosting regions. Fable used the two unused world projects on 80.0.21965. All 573 guide and Lua files and 49 sampled tools matched. The starting [island](../website/bench/data/fable-lighthouse-starter.csv) and [village](../website/bench/data/fable-village-starter.csv) contained a block and avatar. The stock glove had no visible model. The difference in initial content and the newer server patch limit the comparison.

### What happened on the team service

The [NemoChonk-Nano record](../website/bench/data/nemo.json) identifies the model requested and returned on all 480 responses. The service listed both NemoChonk-Nano and Mistral-5-Nano with the same root, `OpenUncensored/NemoChonk-Nano-95B-A7B-Uncensored`. We tested only the former name. That metadata does not independently verify the weights. We dispatched the three tasks concurrently with separate conversations, tools and projects.

| Action log | Time | Distinct requests out of 160 | Median previous tool results in context | Files written |
| --- | ---: | ---: | ---: | ---: |
| [Lighthouse](../website/bench/data/nemo-lighthouse-actions.csv) | 542.955 s | 46 | 3 | 0 |
| [Fishing Village](../website/bench/data/nemo-village-actions.csv) | 550.588 s | 42 | 3 | 0 |
| [Door knocker](../website/bench/data/nemo-knocker-actions.csv) | 723.874 s | 84 | 8 | 0 |

All three sessions reached the action limit. Every request listed files, read a file, searched text or checked the time. The two world projects matched all 2,318 starting files and the three original occupied objects. Both editors ran 80.0.21965 in Europe and matched the original 573 guides and Lua files and 49 sampled tools. The knocker workspace matched its nine inputs. No recipe was submitted, so there was no physics test or edit.

The loop used the same text-only tool schemas, one-action format, sampling requests and output limit as Qwen. The endpoint dropped an unmatched tool message in a synthetic preflight, so results were labelled as project tool output and returned in user messages. The target context was 24,576 tokens, estimated from bytes and reported token counts. The service advertised 524,288 tokens. Repeated reads and the short retained history are observable. The data cannot establish why the model repeated those actions.

An offline reconstruction matched the recorded request hashes for all 480 calls. For each repeat we located the most recent identical tool name and arguments, then checked whether that previous result still appeared in the request. The loop had already dropped it for 113 of 114 repeats on Lighthouse, 114 of 118 on Fishing Village and 76 of 76 on the knocker. This included every one of the 137 repeated file reads. The [action checker](../matterbench/model_trials.py) reproduces these counts using the first occurrence of each action and the number of retained pairs. Five repeats still had the earlier answer available. All five listed files.

### What changed with a larger window

[Context size](https://bench.virtualmatter.ai/harness/context/) compares the original 24K runs with a separate [128K record](../website/bench/data/context.json). Before starting, we specified one more attempt for each brief with no build. The primary question was whether more history would help deliver an editable, playable result. The second question concerned repeated calls. All three original attempts qualified. All six remain visible.

| 128K action log | Stop | Median earlier exchanges kept | Repeats at 24K | Repeats at 128K | Replies cut off at 128K |
| --- | --- | ---: | ---: | ---: | ---: |
| [Lighthouse](../website/bench/data/wide-lighthouse-actions.csv) | 30 min limit | 61.5 | 114/160 | 4/120 | 4 |
| [Fishing Village](../website/bench/data/wide-village-actions.csv) | Handoff at 29 min 14 s | 74 | 118/160 | 9/148 | 0 |
| [Door knocker](../website/bench/data/wide-knocker-actions.csv) | 35 min limit | 38 | 76/160 | 0/62 | 15 |

The new window allowed 124,784 estimated input tokens instead of 18,288. Both reserved 6,144 for the answer and 144 for overhead. The server advertised 524,288 tokens. Both groups used the same model ID, text-only tool schemas, sampling settings, seed sequence starting at 19, rolling history algorithm, 160-reply ceiling and per-brief clock. We ran each group concurrently in isolated workspaces. The original group went first. Server scheduling, elapsed time and sampling can vary. A single pairing per brief cannot establish causation.

The two fresh European editors ran Virtual Matter 80.0.21965. The same 49 tool checks passed. Each workspace matched all 2,318 starter paths and 2,248 file hashes, including 573 Lua and guide files. An autosave and 69 metadata files differed. Both knocker workspaces used nine identical files and the same Studio build. The only changes to the hosted prompts were their clock windows.

Offline reconstruction matched all 352 larger-window request hashes and 350 receipts. Two requests were still pending at timeout. Of the 350 replies, 330 ran tools, 19 reached the output limit and one delivered a handoff. A repeat uses the same method and arguments, including a failed call. All 13 repeats still had the earlier response in context. The same directory search bug affected 13 calls in this group. A separate offline replay on the final workspaces found pre-existing matches for 12 using version 2. That replay did not feed results back to the model.

- **Lighthouse** used direct Lua calls to form a hill with a summit 3.34 m above the editor origin. It left no new files, tower or working light. The [96 central rays](../website/bench/data/wide-lighthouse-origin.csv) and [80 of 104 wider rays](../website/bench/data/wide-lighthouse-terrain.csv) hit editable static terrain. Two of four cut-off replies contained partial text. Neither fragment ran.
- **Fishing Village** handed off three synchronized files. Static terrain measured flat across the centre. It extended to 5.5 m from the origin and missed at 6.5 m on each axis. Six [wider rays](../website/bench/data/wide-village-terrain.csv) hit two 4 m spawn pads from the starter player manager. Those pads earned no credit. The Lua file proposed solid boxes at the landmark positions. The agent did not run that file. We checked the scene as submitted. All [103 samples](../website/bench/data/wide-village-proposal.csv) at five houses, three boats and the pier missed. An initial CSV formatting error occurred after the engine replied. A second identical probe agreed with all the retained raw readings.
- **Door knocker** produced no recipe. Each of its 15 cut-off replies returned empty action text after 6,144 output tokens. There was no hinge test or conditional edit.

Neither terrain attempt received a play score. The images show the settled editor at the end of each run. Each pair of object inventories matched the starter dimensions, including the avatar’s rotation. Only the avatar moved between the two inventory reads, by less than a metre. Static surface measurements are separate from object totals.

### Directory search and the earlier Qwen results

Seven Qwen searches explicitly passed the project root `.`. The tool treated it as a file, producing a directory error each time. Nemo also encountered two directory errors in the knocker run. Both Nemo world runs had zero tool errors. In a separate offline check, [search version 2](../matterbench/project_search.py) returned matches for all seven Qwen queries on the retained workspaces. This tests the tool on saved files. The creators received no new results and their original scores stand.

Qwen reached the Lighthouse time limit after uploading a plan. Its live checks could not find the referenced scene. All [45 probes](../website/bench/data/qwen-lighthouse-landmarks.csv) at the proposed tower, balcony and cottage missed. The village turn finished in 16 min 16 s. It described buildings and boats in Lua tables and returned camera positions without constructing the world. The [99 probes](../website/bench/data/qwen-village-landmarks.csv) cover the five proposed buildings and three boats, omitting the central starter block. All missed. The two requested phone views showed the host loading screen. There were no submitted player controls to exercise on either world.

In the village the starter avatar had rotated. The [oriented bounds](../website/bench/data/qwen-village-bounds.csv) reproduce the larger axis-aligned box from its unchanged local dimensions. Both runs show the final editor at its existing viewpoint after a warm-up and a two-second wait. The guest links and camera selections apply only to playable submissions.

### Lighthouse and harbor checks

The visits files record the requested inputs, the controller position and the active camera after each action. Key durations are requests. System load sometimes delayed key release, especially in Lantern Cove. Subsequent desktop checks kept the focus check before each press and released the held keys directly. We used the resulting positions to guide the next input. We never set the player position. A stop counts as supported when a downward probe finds editable voxels within 30 cm of the reported foot height. The paths files distinguish measured stops from extra samples along straight segments between them. The segments approximate motion and can cut across an obstacle.

The [balcony](../website/bench/data/sonnet-lighthouse-landmarks.csv) test checked the deck around each tower at 15° intervals. All four builds returned 24 hits within 25 mm of their deck heights. The separate walking test records how many of twelve 30° sectors the guest reached in the same walk as the ascent.

The lighthouse probes sampled each tread along its actual spiral. [Skerry Light](../website/bench/data/astra-lighthouse-stairs.csv) has 84 steps in two turns. [Lantern Rock](../website/bench/data/claude-lighthouse-stairs.csv) has 80 in four turns. Both sets of hits were within 13 mm of their expected heights. The live spotlights turned at [26°/s on Skerry Light](../website/bench/data/astra-lighthouse-spin.csv) and [24°/s on Lantern Rock](../website/bench/data/claude-lighthouse-spin.csv). The former used the server clock and the latter a guest clock. The brief required at least 15°/s.

Skerry Light guides forward input along the spiral. Its two runtime modules matched the editor mirror. The creator sent 22 construction scripts through the Lua tool and revised a wall finish in a later call. The review checks both parts of that edit and samples the actual world. Lantern Rock uses free movement with a collision model. A tread hit by itself gives no credit for a playable ascent.

The [Skerry walk](../website/bench/data/astra-lighthouse-visits.csv) went from the pier through the arch to the 18.8 m landing and into all twelve balcony sectors. The initial checker applied the spiral formula to the horizontal approach and landing. After comparing the controller with the recorded positions, we checked the entrance curve, rising helix and straight exit separately. The [support probes](../website/bench/data/astra-lighthouse-paths.csv) found editable voxels within 30 cm at 127 of 128 stops and 75 of 76 intermediate points. One stop above the stairwell missed. A separate [nine by nine scan](../website/bench/data/astra-lighthouse-landing.csv) at 5 cm intervals found support at 37 positions. An 8 m ray missed directly beneath the guest, while the point 5 cm east hit the floor. The guided controller crossed this spot without falling.

The first Lantern Rock walk stopped partway up the stairs when the operator interrupted it to preserve disk space. The [input log](../website/bench/data/claude-lighthouse-visits.csv) retains the missing final reading. The next guest walked from the pier through the automatic door to the 24 m floor and around the full balcony, with stops in all twelve 30° sectors. The hosted click prompt remained over some views while keyboard input controlled the game. [Support checks](../website/bench/data/claude-lighthouse-paths.csv) found editable voxels within 30 cm of all 89 sampled stops and 122 of 128 intermediate points. Four intermediate rays missed around the pier and two near the door struck an object above foot height.

Sonnet’s [Cinder Rock Light](../website/bench/data/sonnet-lighthouse-stairs.csv) has 60 treads rising 12 metres. The measured heights were within 13 mm of their expected positions. The [landmark checks](../website/bench/data/sonnet-lighthouse-landmarks.csv) cover the pier, cottage, tower walls, roofs and balcony.

#### Fable’s Lighthouse Isle

The [first guest view](../website/bench/data/media/vm/fable-lighthouse/walk.jpg) shows the arrival. The [first overview](../website/bench/data/media/vm/fable-lighthouse/player.jpg) shows the island. Both retain the player’s “Click to play” prompt. In seven [beacon samples](../website/bench/data/fable-lighthouse-spin.csv) the beam rotated at 29.96°/s and stayed aligned with the editable lens. The two open doors account for two misses among 143 landmark probes. All [80 treads](../website/bench/data/fable-lighthouse-stairs.csv) were within 1.3 cm of their expected heights.

One continuous [keyboard walk](../website/bench/data/fable-lighthouse-visits.csv) went from the pier through the entrance and up the 13 m spiral. It crossed the lantern doorway and covered all 12 balcony sectors. Net travel was 359.2° at the planned end and 375.2° after continuing past the door. [All 148 stops](../website/bench/data/fable-lighthouse-paths.csv) had native surfaces within 30 cm. Two of 53 intermediate rays fell between boards. [Probes 5 cm to either side](../website/bench/data/fable-lighthouse-planks.csv) hit the deck.

The player sometimes sank below the pier at arrival or reset. In a separate desktop check, the first R left the camera in overview. The [next reset](../website/bench/data/media/vm/fable-lighthouse/reset.jpg) showed the underside of the deck. Seven probes around the spawn found planks at −1.844 m. Forward input reached the pier. Equal 650 ms holds covered 2.39 m horizontally with W and 5.14 m with Shift and W. Mouse look changed the camera direction. A Space press raised it by 39 cm at the measurement.

Both emulated phones supported simultaneous walking and turning. Our first portrait taps used the authored fractions and missed the displayed buttons. The log retains all six. Virtual Matter’s Touch Chrome layout moves them towards the bottom in portrait. The 12 correctly targeted taps with no hold produced no observed state changes. Presses set to 200 ms on a stable pier section opened and closed the overview in both orientations. Delayed Jump readings could miss a whole jump. A [supplemental camera check](../website/bench/data/fable-lighthouse-jump.csv) started a read during each of four presses and confirmed rises of 0.32–0.78 m followed by landings. Reset sometimes put the player below the deck, and sprint lacked a button. Ten of eleven requirements were verified.

#### Cinder Rock on the recovered host

The North American editor stopped while idle. Nine attempts to start the same project returned HTTP 503 before a signed-out guest received the [host capacity message](../website/bench/data/media/vm/sonnet-lighthouse/host.jpg). We withheld the hosted score until the original project reopened on 24 December. The creator session ended on 80.0.21948. We tested the same project on server 80.0.21965 and WebGL client 80.0.503, which shared an engine revision. The source, 49 sampled tools, active voxel components and editable bounds matched. All [109 landmark](../website/bench/data/sonnet-lighthouse-recheck-landmarks.csv) and [60 step](../website/bench/data/sonnet-lighthouse-recheck-stairs.csv) results agreed on hits and misses. Two lens readings varied by at most 0.12 mm.

The first inventory comparison rejected a change from 71 to 77 active server objects. A follow-up identified the six active members of the starter FPS group. The creator’s setup had switched that group off. None contained a mesh or active voxel volume. We kept both counts and measured the displayed camera separately before awarding play credit. All [399 available readings](../website/bench/data/sonnet-lighthouse-cameras.csv) showed Sonnet’s Cinder camera, including the same position and direction as the controller. Six of 405 events lacked a reading. The log retains the startup problems and timeouts. The desktop play prompt stayed on screen even when controls worked.

In the [hosted walks](../website/bench/data/sonnet-lighthouse-visits.csv) we used ordinary keyboard input. The first climb reached 6 m before delayed key releases made the player backtrack. For the second walk we queued releases from the time of the press, without waiting for the browser to acknowledge it. The guest opened the door, climbed from 4 to 16 m in one continuous walk and stopped in all twelve balcony sectors. The final input timed out after 320.2° of net travel. This establishes sector coverage. The [beacon](../website/bench/data/sonnet-lighthouse-spin.csv) turned at 35.99°/s.

The [native support checks](../website/bench/data/sonnet-lighthouse-paths.csv) found voxels within 30 cm of 194 of 195 measured stops and 167 of 169 interpolated points. [Follow-up probes](../website/bench/data/sonnet-lighthouse-support.csv) repeated the two pier gaps and found deck voxels 5 cm to each side. The remaining straight segment crossed the raised rim of the lantern at a radius of 2.68 m. The floor was 8 cm farther out. The original measurements remain in the totals.

Two fingers moved and turned both emulated phones. One of 22 taps without a requested hold changed the control state. Fresh guests tested the same buttons with 200 ms requested contact. Those presses changed the state 27 times in 29 attempts. A reset missed and the door stayed open with the player in its path. Stepping back allowed it to close. Both orientations demonstrated all actions. The operator adjusted the joystick route after overshooting and retained every attempt. The camera file records elapsed dispatch time, including browser delays. The first portrait gesture took over 21 seconds to send. These observations cannot establish input latency or physical phone performance.

#### Cinder Rock in local Studio

The [separate replay](../website/bench/data/cinder-replay.json) uses the two original Lua files and Sonnet’s own rebuilding instructions. A fresh, network-isolated Studio 80.0.21948 loaded the exact pre-dispatch starter scene and the stock voxel and image assets. We omitted the starter sound library. A preflight with the default engine scene stopped before installing anything because the Ocean was missing. Setup and save calls in the second session exceeded the bridge response window. We checked their effects before proceeding and repeated neither. The builder ran once and reported no rejected steps. The browser client 80.0.21332 used the same engine commit. These measurements cover the running reconstruction. They cannot establish persistence on the original host.

The parts, inventory and 60 tread tables matched byte for byte. Of [109 landmark rows](../website/bench/data/cinder-landmarks.csv), 106 also matched exactly. Only the reported distance on three rotating lens samples differed, by 0.12 mm. Hit coordinates, editability and misses all matched. The finite sample cannot establish complete voxel equality.

The [guest](../website/bench/data/cinder-visits.csv) walked from the pier through the hinged door, climbed from 4 to 16 metres and visited all twelve balcony sectors. We measured the [beam](../website/bench/data/cinder-spin.csv) at 35.97°/s. The [support probes](../website/bench/data/cinder-paths.csv) found editable voxels within 30 cm at all 117 recorded stops and 57 of 59 intermediate samples. [Additional probes](../website/bench/data/cinder-planks.csv) at the two misses repeated both and found boards 5 cm to each side. The pier uses 27 cm planks at 30 cm intervals.

On both emulated phones, two fingers moved the camera more than 3 metres and turned it about 20°. Instant taps missed the buttons. The controller polls for fingers still touching the screen. Separate visits with [200 ms press requests](../website/bench/data/cinder-presses.csv) exercised help, running, reset, overview, return to walking and opening and closing the door in portrait and landscape. No physical phone was used. The replay contributed no score or images to the recovered hosted comparison.

In the Astra and Opus villages, we sampled the rear walls and roofs of four buildings and eight directions around a tower. Both returned 48 wall hits and 48 roof hits. The [Kittiwake](../website/bench/data/astra-village-parts.csv) buildings occupy object volumes. [Lantern Cove](../website/bench/data/claude-village-parts.csv) puts them into static editable voxels. Sonnet’s [Saltwind Cove](../website/bench/data/sonnet-village-parts.csv) returned 50 hits each on walls and roofs across its five buildings. Each of the nine boats across the three villages returned nine hits on editable objects. Starter objects are excluded.

The [Kittiwake walk](../website/bench/data/astra-village-visits.csv) entered the Fish Auction and Copper Kettle, crossed the square and came within 0.94 m of each of the five thresholds. [Support checks](../website/bench/data/astra-village-paths.csv) found the floor beneath all 44 stops and 136 of 137 intermediate points. The pier boards were 304 mm wide on 320 mm centres. [Seven additional probes](../website/bench/data/astra-village-planks.csv) at the intermediate miss found a gap with boards on both sides.

In [Lantern Cove](../website/bench/data/claude-village-visits.csv), a guest walked from the pier through the square to all five buildings and entered the inn, loft, cottage and market. The nearest recorded approach to each door was within 1.23 m. The Look action opened the notice board and the story at the shut lighthouse door. The host’s click prompt persisted over the walk in Chromium’s headless shell. Keyboard controls still worked. A second guest lacked canvas focus and a third kept the prompt. The fourth, in full Chromium running headless, accepted the click and mouse movement. We used its first settled overview and reset views. All four visits remain in the input log.

[Ground checks](../website/bench/data/claude-village-paths.csv) found support within 30 cm at 103 of 105 stops and 327 of 327 intermediate samples. At stops 107 and 116 the probe started inside the same stone base by the lighthouse. A [follow-up from 2 m above foot level](../website/bench/data/claude-village-plinth.csv) put the stone 0.948 m above the reported feet. Moving the sample 7.5 cm west found ground 0.146 m below them. The controller reached the door but overlapped the edge of the stone. Both misses remain in the count.

The [Saltwind Cove walk](../website/bench/data/sonnet-village-visits.csv) entered all five buildings. Each threshold was within 18 cm of a recorded stop. Keyboard testing from the pier with 650 ms requested on each hold covered 2.156 m with W and 3.611 m with Shift and W. The source binds Hurry to Shift and has no corresponding touch control. This leaves phone support partial.

In [Saltwind Cove](../website/bench/data/sonnet-village-paths.csv), 64 of 70 stops and 142 of 144 intermediate probes hit within tolerance. Five stops repeat the arrival position. The pier uses 30 cm planks at 34 cm intervals. A [second scan](../website/bench/data/sonnet-village-planks.csv) reproduced all eight misses and found decking 8 cm to each side along the pier. These gaps did not prevent the walk.

The two server inventories are taken at different times. The independent checker pairs volumes by editability, centre and dimensions. Fixed volumes must match exactly. For Kittiwake’s three moving boats, the review allows 16 cm of centre movement and 20 cm of change in world bounds. The turning Fresnel lens has a fixed centre and height. These are inspection tolerances chosen after examining the authored movement.

#### Fable’s Gullhaven

The [source and measurement record](../website/bench/data/fable.json) identifies the original submission by hash. All 100 building wall and roof probes hit. Four openings led inside. Six overhead rays through Gannet reached the water surface instead of the boat. Five independent water checks found that same height. A [side survey](../website/bench/data/fable-village-hulls.csv) hit editable hulls at 30 of 30 points above the waterline across the three moving boats.

One [keyboard walk](../website/bench/data/fable-village-visits.csv) approached all five buildings and entered the tavern, fishmonger, boat shed and chapel. The controller checks a list of rectangles. A [support scan](../website/bench/data/fable-village-paths.csv) found a surface within 30 cm at 98 of 102 stops and 201 of 206 intermediate points. One intermediate ray fell between planks. The [repeat scan](../website/bench/data/fable-village-planks.csv) hit the pier 5 cm to either side.

The [clearance check](../website/bench/data/fable-village-clearance.csv) cast a vertical ray from 1.75 m to 25 cm above each sampled position. It intersected the starter block at two interpolated points, a shrub at four points and an anchor base at two. The return walk passed 1.62 m east of the block. Five points along that crossing were clear. The extra return leg stopped on the quay before reaching the pier. These centerline samples do not certify collision handling or full body clearance.

On desktop, 650 ms with W moved the guest 2.73 m and Shift with W moved it 4.42 m. On the two emulated phones, simultaneous stick and look gestures moved 4.13 m in portrait and 3.07 m in landscape while turning about 22°. All ten taps changed the view or reset the guest to the arrival position. Sprint had no labelled touch control. Nine of ten requirements were verified.

## Farm on Virtual Matter 80

One farm each from GPT-6.3 Astra, Claude Opus 5.6 and Claude Sonnet 5.6, using [the farm brief](../tasks/farm.json) and a 30-minute limit. The [record](../website/bench/data/farm.json) holds every outcome with its evidence. All three used high effort, the same project tools and engine build 80.0.21965. The requests match after the clock is masked.

| Model | Coding tool | Time | Verified | Not verified |
| --- | --- | ---: | ---: | --- |
| GPT-6.3 Astra | Codex CLI 0.178.0 | 1,745.4 s | 13 of 13 | None |
| Claude Opus 5.6 | Claude Code 2.1.357 | 1,721.1 s | 12 of 13 | Animal behavior |
| Claude Sonnet 5.6 | Claude Code 2.1.357 | 1,706.0 s | 10 of 13 | Sounds, cow approach, phone controls |

Astra was added a day later, after the other results were known. Codex also gave it a sandboxed shell and patch tool of its own. Its first two play sessions had void animal readings, because the guest returned zeros for those objects. Both were kept and repeated with a corrected reader. The game-specific reader for each farm was written after delivery. Sound was measured, not judged by ear. Phones were emulated.

One attempt per model cannot rank the models or isolate a model effect.

## Prop interiors and catalogue

GPT-6.3 Astra, Claude Opus 5.6, Sonnet 5.6 and Fable 5.2 each wrote six props from the same text, one answer each, without tools or pictures. Claude Opus 5.5 and GPT-6.2 Astra judged every pair in both orders from unlabelled drawings. Neither competed. A judge names a winner only when both orders agree, and a model wins when one judge names it and the other does not name its opponent. Wins, ties and losses over 18 pairs each:

| Model | Outside | Inside |
|---|---|---|
| GPT-6.3 Astra | 14 · 3 · 1 | 9 · 1 · 8 |
| Claude Sonnet 5.6 | 8 · 4 · 6 | 11 · 2 · 5 |
| Claude Opus 5.6 | 7 · 2 · 9 | 8 · 2 · 8 |
| Claude Fable 5.2 | 0 · 5 · 13 | 4 · 3 · 11 |

The judges gave the same verdict on 20 of 36 outsides and 19 of 36 insides, and named opposite winners on 7 and 4. One answer per prop cannot rank the models. Astra ran in Codex CLI, the others in Claude Code, each at its default effort. Astra and Fable were added on 25 December, after the first results were known, with the judging rule written down before their answers.

In the first round, Claude Fable 5.2 judged Opus, Sonnet and Haiku 5.5. From outside, Opus won 3, tied 1 and lost 2 against Sonnet. Cut open, it was 2, 2 and 2. Both beat Haiku on all six, and one Haiku prop failed to build. The [record](../website/bench/data/cutaway.json) keeps the two rounds apart, with every judge's reasons. Soft-edged paint was offered in the brief but failed in our kit in the engine. It removed paint from some engine pictures, most of all Fable's stove. The judged drawings were not affected.

Claude Opus 5.6 made all 222 props in the [catalogue](../website/bench/data/props.json) in eight sessions on 24 December 2026. A day later GPT-6.3 Astra made two of the eight batches again, 54 props, from the same first request, brief, kit and follow-up at the same medium effort. Both batches were chosen before any Astra output, and all 54 are shown. The coding tools differ: Claude Code for Opus, Codex CLI for Astra. The sheets have no quality score, and one session per batch cannot rank the models.

## Guide access and capture workflow

Six isolated GPT-6.3 Astra runs used Codex CLI 0.178.0, high effort, a fresh iteration 79 project and a 1,800-second budget. Each request included phone controls and editable voxel construction. The server reported revision `eec79663d50788b23f8558b28c30138dbd866c69`. Each row shows verified requirements out of applicable requirements. No partial credit.

| Brief | Original capture, project guides | Two-pass capture, project guides | Two-pass capture, indexed guides |
| --- | --- | --- | --- |
| Lighthouse | L01 Gannet Rock 10/11 | L02 Saltwick Sound 10/11 | L03 Eider Light 11/11 |
| Fishing village | V01 Brinewick Bay 9/10 | V03 Skerry 9/10, timed out | V02 Gullhaven 9/10 |

The [indexed guide study](../phase2/indexed/DESIGN.md) compares the last two columns. Each indexed creator used the lookup tool twice. The all-requirements outcome was 1/2 for indexed access and 0/2 for the project guides. Fixed allocation and one attempt per condition per brief limit interpretation. The lookup tool and directions changed together.

The first two columns are an exploratory harness comparison. The revised tool rendered a warm-up and waited at least two seconds at the same pose. Its directions changed too. The two comparisons reuse the middle column. All six worlds retain their original outcomes, including the saved timeout. Touch was partial on five builds, with obstructions or missed actions recorded in the original reviews. Touch checks used phone emulation.

Each submitted construction recipe was checked against the source archive, server inventory, named parts and landmark samples. The six inventories contained 24, 29, 14, 28, 28 and 53 active occupied editable volumes in slot order L01–L03 and V01–V03. V01 also had an inactive named volume. Each server had 11 inspection and editor mesh components. There were zero meshes on the inspected project parts. A native polyhedron brush writes editable voxels. Appearance remains unrated.

## Platform iterations

The [Lighthouse](https://bench.virtualmatter.ai/platform/) and [Fishing Village](https://bench.virtualmatter.ai/platform/village/) comparisons pair L02 and V03 with new Astra draws on iteration 80. Both sides use GPT-6.3 Astra at high effort, Codex CLI 0.178.0, project guides, a 30-minute limit and the same registered two-pass capture interface. The requested follow-up was recorded before either new Astra draw. The earlier plan to use the installed CLI 0.180.0 for the worlds was superseded when the original version became available. The iteration 80 operator adds a guard against mesh construction and unbounded Lua. The trial records count its interventions.

Each release supplies its own starter and API. Version 79 ran first. These are exploratory pairs with one attempt per release and brief. The same 80 attempts also appear under Models. Reusing an observation does not add another independent draw.

### Voxel tools

[Voxel tools](https://bench.virtualmatter.ai/platform/tools/) compares the available methods on running Studio servers. Browser type, screen size and output device are outside the platform axis.

| Build | Branch | Revision | Selected tools exposed |
| --- | --- | --- | --- |
| 79.0.21824 | release/iteration079 | `eec79663d50788b23f8558b28c30138dbd866c69` | 17 |
| 80.0.21948 | release/iteration080 | `28152af6e6bce0e082d5e4677657c099ee5bba4a` | 49 |

The sample includes five basic constructors and the union of 44 names declared on Vox, Shape and Noise at both revisions. Each name counts once. We constructed the basic brushes and checked method availability on the relevant factory or instance. This checks access. It does not evaluate every function. The earlier declaration file omitted Vox:SharpNormals even though the 79 server exposed it. The measured difference is 32 additional tools.

The initial namespace check missed 18 instance methods on 80. We corrected the lookup on both versions. A pilot 53-row grid clipped the first ring. The final [probe set](../scripts/iteration_tools/) used a 73 by 69 grid for both versions, with two fresh, isolated Studio processes per version in order 80, 79, 79, 80. No model was used. A script made a 50 cm ring in an empty 128 voxel/m volume, using a torus if available and a cylinder with a cylindrical cut otherwise.

Both versions registered a bound of 0.5 × 0.125 × 0.5 m, four positive rim samples, an open center, editable data and zero meshes. The 79 fallback used two edits and returned 2,823 depth hits. The 80 torus used one edit and returned 2,263 hits. The full measurements repeated exactly on both releases. The different profiles reflect this particular script. The counts do not measure quality or the ability of a model to emulate a missing tool.

## Door knocker

In a separate isolated iteration 80 trial, GPT-6.3 Astra used extra-high effort and Codex CLI 0.180.0. The plate and moving ring were editable voxels. The origin was 32.826 mm from its expected position after reload, outside the 6 mm limit. The scored attempt stopped before input. The conditional 35° edit was skipped. The [unscored playback](https://bench.virtualmatter.ai/knocker/) peaked at 53.586° and produced no qualifying strike. [Hand-built controls](https://bench.virtualmatter.ai/controls/) are separate.

Opus supplied two editable bodies with 374 and 43 occupied blocks. The first empty Studio timed out on a save before it received any creator code. We preserved that failure and loaded the same submission into a fresh Studio. After reload, the ring origin was 39.507 mm from the expected location. The scored lift and edit were skipped. A separate [unscored test](../website/bench/data/claude-knocker.csv) recorded 240 ticks with 96 held. The angle stayed near −6° with no qualifying strike. The encoded clip was 2.53 seconds shorter than the capture clock, so the comparison uses the original front and side views.

With Opus’s original bodies still loaded, the desktop player received keyboard and mouse holds and releases. Two touches moved the camera 1.45 m and turned it 6.50° in portrait and 1.68 m and 6.49° in landscape. Reset and overview worked. All three guests registered the inputs and failed the physical lift check. These were separate browser observations using emulated touch.

Sonnet’s plate and ring had 348 and 76 editable blocks and no meshes. The first request to check that the scene had reloaded timed out. The same Studio reported the expected load count, saved files, manifest, player and bodies in a separate read before the observer was attached. We continued on this scene with one bake, one reload and one original lift. The ring origin error was 0.398 mm.

The [Sonnet physics trace](../website/bench/data/sonnet-knocker.csv) passed the 60° motion checks. We measured a 60.077° peak, a strike at 1.897 m/s and a final error of 0.017°. The required video was 1.327 seconds shorter than the capture clock. The evidence package is incomplete. We excluded that clip and kept the 240 motion samples and both original stills. The unchanged-object challenge and edit did not run. The browser checks were separate from this measurement.

Qwen supplied a recipe whose manifest lacked the required schema field. Studio stopped before creating the bodies. There was no lift, guest test or edit. We left every submission unchanged.

The knocker used a different brief and extra-high effort. It remains separate from the medium and high world pairs.

### Fable’s unscored playback

The first empty Studio could not register the submitted Lua asset. No bake or player input happened there. A fresh Studio loaded the identical file and applied all 122 construction operations. After saving and reloading, the plate and ring had 383 and 81 occupied blocks at 128 voxels per metre. Both were editable. Neither used meshes. The ring began 21.86 mm from its expected position, outside the 6 mm tolerance. The scored sequence stopped before input. No 35° edit was issued.

The [separate playback](../website/bench/data/fable-knocker.csv) measured 240 ticks with 96 held. The ring reached 11.29° with no qualifying strike. The encoded clip was 9.819 seconds long against an 11.110 second clock. The site provides stills and the trace. In supplemental browser checks, keyboard, mouse and both emulated touch orientations registered lift and release. All four ended more than 14° above rest. The [held](../website/bench/data/media/fable-knocker/held.png) and [released](../website/bench/data/media/fable-knocker/released.png) images show the same desktop camera. Reset and overview worked and both phone tests moved and turned simultaneously.

## Reasoning effort on Virtual Matter 80

The [effort comparison](../website/bench/data/effort.json) adds two separate GPT-6.3 Astra sessions. Each used a fresh European editor, iteration 80.0.21965, Codex CLI 0.178.0, the same nine project methods, the same 1,800-second limit and the same request apart from the UTC window. The only intentional change to the normalized command was reasoning effort. All 573 Lua and guide files and the 49 sampled engine tools matched. The remaining files differed in scene content, metadata and some starter sounds. High ran first and its two scores were already known.

Both medium launchers stopped at about 06:27 UTC on 24 December. They exited with status 143. Both Codex clients logged a broken output pipe, and neither recorded a completed turn. The cause is unknown. We estimated elapsed time from the final error timestamps. Token totals are unavailable. We kept each saved project, without a retry or any repair. Treat this as a comparison of the saved outcomes. The lost time and a single attempt per setting limit what can be inferred about reasoning effort.

On [Lighthouse](https://bench.virtualmatter.ai/effort/), North Light met 11 of 11 checks at medium effort in about 26 minutes, as did Skerry Light at high effort in 29 min 33 s. North Light used 17 editable voxel volumes. We measured a 32°/s beam aligned with its rotating voxel lens. The [80 stair centres](../website/bench/data/medium-lighthouse-stairs.csv) were within 1.94 cm of the intended heights. We walked from the pier through the open door, used forward movement on the guided two-turn spiral and reached all twelve balcony sectors. A separate walk entered the cottage. The [path probes](../website/bench/data/medium-lighthouse-paths.csv) found support within 30 cm at 90 of 94 stops and 113 of 114 intermediate samples. All five misses repeated. [Neighboring samples](../website/bench/data/medium-lighthouse-planks.csv) found boards within 5 cm on each side. Walking and turning together, Reset, Overview and return worked in both phone emulations. The landscape test also reached the balcony.

On [Fishing Village](https://bench.virtualmatter.ai/effort/village/), The First Catch and Kittiwake both met 10 of 10 checks. The medium build had 35 new occupied voxel volumes after excluding two starter objects. We hit 48 wall and 48 roof samples on five buildings and 27 samples on three boats. One continuous walk reached the square and all five doors and took us inside the inn and chart room. All [66 stops and 99 intermediate samples](../website/bench/data/medium-village-paths.csv) had native support within 30 cm. Simultaneous walking and turning, Reset, Overview and return worked in both phone emulations. Neither comparison used a physical phone.

The medium village received guest images at 134.361, 146.078 and 174.121 seconds, before the first editor capture at 232.708 seconds. A session invitation was visible in the guest. The release includes the three earlier timestamps and hashes. The side-by-side First capture view uses each creator’s first editor image.

## History

Commit `0206211` preserves the retired scene study and all of its allocation and replay records. Its data is excluded from this release. The original Phase 2 registrations and archived comparisons remain unchanged.
