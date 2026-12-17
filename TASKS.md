# Task authoring

A task is one JSON document under `tasks/`, named after its stable ID. [The schema](task.schema.json) is executable. [Signal Rock](tasks/signal.json) is the smallest example. Suite files map task IDs to versions. The runner validates that each pinned version exists and hashes the complete spec. Do not silently edit a released criterion. Update the version, suite and changelog, and retain prior snapshots in Git.

## Current catalog

| ID | Brief | Automated evidence in the controlled Three.js kit | Separate review |
|---|---|---|---|
| [000 signal](tasks/signal.json) | Small signal tower | Two W presses move at least 0.6 m from a supported start. An amber beam longer than 0.8 m and above 2 m sweeps at least 0.262 radians in one second. E hides then restores the same visible light. See the [pixel and color thresholds](METHODOLOGY.md#evidence-layers). | Coastal appearance and quality of the signal. Smoke success counts three functional criteria only. |
| [001 lighthouse](tasks/lighthouse.json) | Explore a lighthouse and its shore | Enclosed tower, reachable doorway, 24 supported 0.25 m rises, exit to a 6 m platform, moving light. | Tower identity, full encircling gallery, cottage, pier and vegetation. |
| [002 village](tasks/village.json) | Fishing harbor | Walk through two openings and check side and rear enclosure at the expected room coordinates. | Distinct architecture, paths to every door, boats, harbor, social space, story and style. |
| [003 railway](tasks/railway.json) | Ride underground | Descend, board a carriage, start it, compare intermediate and endpoint passenger positions, exit and surface. | Verify the town, stops and tunnel from independent viewpoints. |
| [004 treasure](tasks/treasure.json) | Two-player treasure hunt | Two independent pages exchange movement. Require both occupants, alternate ten pickups, revisit items, check replicated visibility and counters, both victory displays and reset. | Island identity and explanation of play. A separate distributed session test is outstanding. |
| [005 evolving](tasks/evolving.json) | Ten persistent edits | Recheck previous routes after every change, including movement, two bridge crossings, a blocked water route, three underground connections, train, NPC motion, illumination, a second player and contributions to the same tally. | Building count and retention, rail architecture, design of the hunt, connected new district and last-turn aesthetic preference. |
| [006 farm](tasks/farm.json) | Litterbox Two | Separate practical source pilot. No equivalent validated behavior probe on both platforms yet. | [Inspect two feeding cycles](docs/FARM_PROTOCOL.md), a walk through the barn, sound, distinct foraging, crops and surface detail. |

## Mobile controls

Starter 1.3.0, farm 1.2.0 and smoke 1.2.0 require touch and native construction in every request. Evolving World is now 1.3.0 and the other tasks are 1.2.0. Include the same two final paragraphs as Signal Rock in each new prompt, including every update to an existing world. Give each new gameplay action an on-screen control. Test two simultaneous touches and verify release, reset, overview, readable instructions and thumb access at 390 × 844 and 844 × 390. Keep desktop input working.

The [active Phase 2 registration](https://bench.virtualmatter.ai/phase2/voxel/) checks phone access and construction separately. The controlled archive kit reports phone usability in the evaluation rubric and supplies player controls. Its existing automatic score covers the same original probes. A passing historical score is insufficient evidence of touch support. The [frozen task catalog](docs/history/keyboard/README.md) keeps archived prompts and hashes available offline.

## Construction in the assigned medium

Pair the shared prompt with the instructions for its environment on every request. The [Phase 2 constructor rules](phase2/registration-voxel/medium.py) apply to all its tasks and follow-ups. For an independent project use the corresponding guide from `matterbench/guides`. Build physical scenery and moving objects with the native Vox API in Virtual Matter. Use editable scene geometry in Three.js. HUD elements, lighting and non-solid effects have limited exceptions. A voxel foundation with mesh houses fails the Virtual Matter assignment.

Inspect source, delivery and the running result together. Sample roofs or walls above ground level. Adapt [inspection.lua](phase2/registration-voxel/inspection.lua) to the observed world coordinates. Distinguish an object hit from the terrain below it. Examine client-only shapes and moving features as well. A screenshot or component count alone cannot verify the medium. Report inconclusive readings as unverified, keep failed attempts and include diagnostic evidence. The archive kit has no automatic medium verdict. An offline Lua parse cannot establish native construction.

## Earlier versions

[The touch-only catalog](https://github.com/AtomontageInc/matterbench/tree/7062afdcdbbdd942aed4d0b173e6b07bb661230b/tasks) predates the native construction requirement. Keep these records separate.

The standalone farm suite 1.0.0 is a separate extension. It keeps the original starter and field study intact. Its standard source pilot uses an empty workspace on both targets.

Starter 1.1.0 pins Evolving World 1.1.0 and four 1.0.0 tasks. The 1.0.0 evolving task left bridges and tunnels entirely manual. Keep the two task versions separate. The later renderer also checks enclosure and visible light changes. Do not attribute a change in coverage to the agent.

## Add a task in a fresh checkout

```sh
python - <<'PY'
import json
from pathlib import Path
task = json.loads(Path("tasks/signal.json").read_text())
task.update(id="harbor-study", number="101", title="Harbor study", version="1.0.0")
phone = task["turns"][0]["prompt"].split("\n\n")[-1]
task["turns"][0] = {
    "prompt": "Make a navigable tidal pool with a timber footbridge.\n\n" + phone,
    "requirements": [
        {"id":"cross", "criterion":"Walk from one bank to the other without entering water.", "probe":"review"}
    ]
}
task["evaluation"] = "Start on one bank and record a continuous crossing."
task["rubric"][-1] = "readability of the crossing"
Path("tasks/harbor-study.json").write_text(json.dumps(task, indent=2))
Path("suites/harbor.json").write_text(json.dumps({
    "id":"harbor", "version":"1.0.0", "tasks":{"harbor-study":"1.0.0"}
}))
PY
matterbench validate
matterbench list tasks
matterbench run --suite harbor --dry-run
```

A new task with no dedicated fixture currently receives the generic signal control for pipeline testing. Use a configured model or author an independent control in `fixtures.py` before using its output. Unknown probes need review. Add actual input replay to `browser.Probe` with both passing and deliberately broken controls. Define equivalent evidence for every adapter before comparing. Keep environment technical instructions in `matterbench/guides/` and fixed route details in `routes.json`. A technical route may narrow the design space, so include it in releases.

The `assets`, `domain`, `kind`, `categories`, `references` and `turns` fields allow later reference reconstruction, individual assets, editing, physics and optimization studies. Asset-assisted execution needs an explicit licensed-asset adapter. It currently fails closed instead of silently ignoring references. Do not pool scratch and assisted work.

## Play the controls

The player uses a fixed world grid. W goes north (negative Z), D east. Each tap moves 0.5 m. Drag to orbit, scroll to zoom, V for first-person perspective and 1 through 4 for camera presets when present. Positions remain world-relative when looking around. R resets.

- Lighthouse starts at the entrance approach. Tap W seven times, A three times, then W, D, S, A six times each. Step S once, D three times and S three more times. V shows the view from the gallery.
- Village starts in the lane. Go eight taps left or right, then six forward. Return to the lane before crossing to the other building.
- Railway starts opposite the stairs. Press W twelve times, E to board, E to start, wait until stationary and E to get off. S twelve times returns to street level. Use the interior preset to watch the carriage underground.
- For Treasure in the static gallery use two tabs at the same HTTP origin. On localhost choose **Second player**. For independent profiles use [shared replay](REPRODUCIBILITY.md#independent-clients-and-replays-from-a-zip). Move one avatar four steps left and the other four right. Advance each by pairs of W taps to collect five gems each. R restarts both.
- Evolving World shows the latest controls at every turn. From the final spawn go twelve taps forward, then press F on the hatch. Walk six taps left or right and press F to surface. For the train reset, move ten taps left, then four forward. N toggles lighting.

This is a fixed-step controller with a box-based collision model. Semantic coherence, ceiling clearance, physical realism and arbitrary alternative routes still need human inspection.
