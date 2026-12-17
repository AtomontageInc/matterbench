# Virtual Matter engineering observations

The team sponsoring MatterBench also develops Virtual Matter. These are engineering hypotheses with specific tests. Priorities weigh the effect on the user, strength of the evidence and likely cost of testing a fix. We have no measured return on implementing these changes. Frozen submissions and their grades stay unchanged.

## First priority for reliability · recover a save after a restart

**Potential work loss. Begin with diagnostics and a recovery test.**

The [fourth request](https://bench.virtualmatter.ai/phase2/results/e03/#stage-4) added a station and moving train. During a save the engine service reported a crash and automatic restart. This is one incident in one ongoing creation. The [event extract](results/e03/04/vm/recovery.json) and [action log](results/e03/04/vm/activity.csv) show what the creator could observe.

- The full save at action 40 returned HTTP 504. The next hierarchy operation returned HTTP 503. At action 43 the diagnostics service dated a crash to 05:13:06 UTC on December 17, 2026 and reported that earlier errors were gone. These observations cannot establish the triggering operation.
- After the restart the town had 74 children. The train and remote halt were missing. The creator invoked its own build again. It found 91 children, completed another save, then received a clean hierarchy report. The 143 seconds between the failed reply and the clean report include work and testing. This is about 24% of the ten-minute request budget. We cannot assign all of that time to the incident.
- The [server samples](results/e03/04/vm/native/railway.csv) and [guest ride](results/e03/04/vm/phone3/rail/landscape.csv) show the recovered result. A repeated reminder of the same crash in the error stream should count as one incident.
- In the short term, return a durable operation identifier with the last acknowledged save, restart timestamp and status of any prior request whose response was lost. Keep a short diagnostic history across a restart. Describe how to compare object counts and named landmark presence before deciding whether to rebuild. A screenshot alone cannot establish what survived a save.
- Reproduce with a separate non-scored copy. Compare a save immediately after the final edit queue drains with one after a stable interval. Test persistence of hierarchy and content separately after reopening. Record operation traces and memory use. If the restart reproduces, investigate the failing save stage. Consider atomic recovery of the last complete revision if partial persistence recurs. We lack evidence to prescribe an engine redesign.

## 1. Keep app offers clear of movement controls

**High impact for phone access. Start with the player interface.**

A visitor can walk and turn at the same time, inspect the town and reset. The host can then cover the joystick with an offer to download the native app. The game cannot reliably choose a free corner if the host can place a panel over its canvas during play.

- The issue affected the third of four saved requests in the [earlier phone study](https://bench.virtualmatter.ai/phase2/results/e02/#stage-3). It appeared again in both orientations in the first three states of Bellwater E03 and in the software-rendered portrait test of the fourth. These are repeated observations in a small set of environments, not an incidence rate for phone owners.
- Compare [before](https://bench.virtualmatter.ai/phase2/results/e03/01/vm/phone/portrait-walk-turn.jpg), [after reset](https://bench.virtualmatter.ai/phase2/results/e03/01/vm/phone/portrait-reset.jpg) and [landscape](https://bench.virtualmatter.ai/phase2/results/e03/02/vm/phone/landscape-reset.jpg). The [input log](results/e03/01/vm/phone/touch.json) records movement and reset even with the user-facing obstruction.
- In [request five](results/e03/05/vm/phone/touch.json), the landscape canvas measured 459 × 338 before the gesture and 459 × 244 at the next reading. The [first input frame](https://bench.virtualmatter.ai/phase2/results/e03/05/vm/phone/landscape-walk-turn.jpg) shows the offer over the controls. Both position and yaw stayed unchanged. Portrait motion worked. A resize of 94 pixels is large enough to invalidate an initial stick position. Timing and occlusion are both plausible causes. Log the canvas rectangle and pointer targets at touch start, movement and release to separate them.
- In Brinewick Bay the [first portrait tap on Reset](https://bench.virtualmatter.ai/phase2/results/v01/01/vm/phone/portrait-reset.jpg) left the camera overhead, 45.64 m from the start. In landscape the panel covered the pad and Reset remained available. The [repeat](results/v01/01/vm/action/touch.json) entered the Lantern Inn by touch in both orientations and returned to the pier. The prompt was absent during the repeat. This observation does not isolate a cause for the prompt.
- In the [final Bellwater test](results/e03/10/vm/phone/touch.json), the portrait gesture rotated the camera 72.7° with no forward movement. The landscape movement reading was unavailable. The [accelerated repeat](results/e03/10/vm/action/touch.json) moved 8.65 m and 10.34 m while turning 21.1° and 24.4° respectively. Both resets returned to the starting position. A successful repeat demonstrates that the game supports the gestures. A visitor who encounters the obstruction still has a problem.
- The [first scored lighthouse pair](https://bench.virtualmatter.ai/phase2/results/l01/) shows this issue in a different game. In [the first landscape gesture](https://bench.virtualmatter.ai/phase2/results/l01/01/vm/phone/landscape-walk-turn.jpg), the offer hid the walking pad. The [position and yaw](results/l01/01/vm/phone/touch.json) stayed fixed. The same browser later reached the overview. The [accelerated repeat](results/l01/01/vm/action/touch.json) walked and turned in both layouts and climbed all the way to the balcony. The phone trials used emulation on a heavily loaded computer. Timing, rendering and load can all affect whether the offer appears.
- Close the notice with its × for an immediate workaround. Test placing the offer outside the game or presenting it before play. Keep it dismissible. If overlays are essential, expose the unobstructed rectangle and a change event to the SDK. Instructions about thumb placement alone cannot solve the overlap.
- Replay the same signed-out Chromium test from a clean profile on a slow renderer. Capture the host and game together after every action, then walk again without dismissing a notice. Repeat on actual Android and iOS hardware. Check both orientations, including after a viewport resize.

## 2. Make voxel construction an explicit, inspectable workflow

**High research impact. Documentation and example first, optional CLI support second.**

The agents in two earlier independent town projects produced attractive geometry using indexed triangles. The assignment allowed it. Those projects answered a broader question about the editor. They provide no test of voxel construction. This was an ambiguity in the assignment. The observations do not show an engine failure.

- [Larkwater](https://bench.virtualmatter.ai/phase2/results/e01/04/vm/source.zip) and [Bellwater E02](https://bench.virtualmatter.ai/phase2/results/e02/04/vm/source.zip) each returned zero voxel surfaces from 25 house probes. [The excluded lighthouse control](construction/cal/anchored.csv) returned 17 editable hits. All three scenes had active mesh components. Banning every mesh anywhere in the editor would reject the lighthouse too.
- The [registered instruction](registration-voxel/medium.py) now names Vox operations, editable content, permitted effects and reconstruction. The [first new town](https://bench.virtualmatter.ai/phase2/voxel/#first-native) returned 25/25 editable house hits and 20/20 beside its windows. We have a working example, with many possible differences between projects. We cannot estimate how often the instruction will succeed from this example.
- Put a small server-side sequence in the public authoring guide. Create a voxel volume, stamp a primitive, remove a doorway, wait for the queue, save and verify the feature in a clean guest. Explain how to target common terrain versus a particular object. Include the difference between a polyhedron brush and an indexed triangle renderer.
- Consider a read-only inspector that accepts a root object and coordinates. Return the component type, hierarchy path, whether object content is occupied and editable, world bounds and voxel ray hits. Distinguish server occupancy from the streaming client’s local view. Provide the origin and axis convention. Preserve misses. A screenshot is helpful for choosing the location but cannot identify its representation.
- Evaluate the inspector on the two earlier negative cases, the positive lighthouse, a mixed scene with a mesh house on voxel soil, a client-only facade and a hollow doorway. Rerun a fresh registered population after any change. Never give these cases to a scored creator.

## 3. Report guest readiness, focus and timeouts together

**High debugging impact. Separate browser, bridge and platform evidence.**

The creator tried to see the player’s actual camera and confirm its controls. In [E03 request one](results/e03/01/vm/activity.csv), actions 120 and 124 were read-only client calls that returned HTTP 504. Four guest actions lost the canvas. Two keyboard actions lacked focus. The same project subsequently ran. The final idle observation after [our desktop walk](results/e03/01/vm/walk/touch.json) also lost its game surface. Request two recorded no failed creator actions. These counts describe the observations. They do not identify the cause of the disconnection.

- Add a diagnostic response for the active guest with its connection state, current viewport, last rendered frame time, focus, pending scene loads and error stage. Separate transport success from completion of a requested edit. For writes, an ID that can be queried after a timeout would make recovery safer than repeating the operation.
- Document the steps to focus the player and choose the intended client. The calibration and E02 also encountered a client-target error. A caller should get a clear distinction between no client, several clients and a client that failed to respond. Keep identifying information out of public transcripts.
- Run the same captured workload in a signed-out hardware-accelerated browser and the current software-rendered browser, first alone and then under comparable concurrent load. Measure time to first responsive frame, action success, loss of focus and reconnects. A client screenshot plus a monotonic frame timestamp would distinguish a stale view from a loading canvas. Delay conclusions about renderer architecture until that comparison is available.

## 4. Show the cost and completion of large edits

**Potentially high impact. Establish frequency before engine work.**

In the [excluded calibration](https://bench.virtualmatter.ai/phase2/calibration/) one large edit hit the frame-stall limit. The creator recovered. Bellwater E03 instead uses a queue of native edits with completion callbacks. These observations cannot establish which strategy has better throughput.

Document a bounded queue and progress checks for common edits. Report the offending operation, elapsed time, queue depth and partial completion status on a stall. Benchmark a fixed set of additions and cuts at several resolutions and batch sizes. Check final occupancy, time to guest visibility and persistence after reload. Consider scheduling changes only if valid bounded workloads still stall.

## 5. Separate project transfer from creation failures

**Low-cost improvements to setup and measurement.**

During calibration the first pull needed one retry after HTTP 403. The project list lacked the play URL. A normal embed command supplied it. Two attempts to transfer a 94 MB terrain asset into the workspace failed at the benchmark bridge’s former 16 MiB limit. The official CLI had already received the file.

The scored setup permits a retry against the same editor and removed the bridge limit before opening scored sessions. Keep initial provisioning and delivery times separate from creative time. A documented guest-link lookup and a transfer diagnostic that names the failing hop, file size and retry behavior would reduce uncertainty. Reproduce with a large, public test asset and verify both file hashes before changing the project service.

**Observed again during preparation for the release comparison.** Six of nine initial pulls on the same release reported success with incomplete starter sets. Two returned about 306 MiB less than the complete set. The launcher retained the same hosted projects. Repeating the pulls before the corresponding creators started recovered all 2,291 paths and the same 581 project text files on each. See the [preparation measurements](initial-conditions.json) and [version notes](RELEASES.md#starter-data). The CLI result alone could have led an evaluator to attribute missing resources to an agent.

Have the service return an expected per-project file manifest and byte counts with the transfer. Verify that manifest on disk before reporting success, identify incomplete files and support resuming only those files. In the interim, document a completeness check. Screenshots cannot show whether an unused asset is missing. Test the change with fresh editor pulls and interruptions. Record first-attempt completeness, bytes repeated and time until a verified project is ready. This is a tooling fix with high potential impact on repeatability. These nine preparations do not measure service-wide incidence.

## 6. Keep the requested device when reopening a guest preview

**Evaluator and agent tooling. Low cost to test.**

The [creator log for moving residents](results/e03/05/vm/guest-issues.json) records two missing game surfaces, three waits and one failed tap. These are several calls during one request. The creator closed its phone guest. The next tap opened a new browser context using the default desktop device, which has no touch input. The [independent touch run](results/e03/05/vm/action/touch.json) successfully boarded the train. This last error is attributable to how the agent used the preview bridge. It gives no evidence that the game rejected the input.

- In a new tool version, include the requested and actual device, viewport and current loading state in the response to every action. Preserve explicit device selection across preview closure or require it when creating a replacement. Tell the caller how to retry a tap in a touch context.
- Test opening a phone, closing it, then tapping with and without a device argument. Check that the tool reports the active device and refuses ambiguous input before sending it. Keep a distinct case for an unloaded surface. A screenshot cannot diagnose browser input capabilities.
- One client-side simulation also hit HTTP 504. A subsequent call could still observe the guest. The timeout alone does not establish that the simulation stopped. Use small batches with checkpoints for long diagnostics and return operation status as proposed above.

## 7. Make differences between editor captures and guest views visible

In Gannet Rock, the first [editor overview](https://bench.virtualmatter.ai/phase2/results/l01/01/vm/overview.jpg) shows black behind the island. The [landscape guest overview](https://bench.virtualmatter.ai/phase2/results/l01/01/vm/action/landscape-overview.jpg) shows sky, water and the warm beam. The views share an eye position and heading, but the client, aspect ratio, clock and visible controls differ. The editor capture used the submitted pose and a two-second settling delay. This comparison alone cannot isolate why the backgrounds differ.

Brinewick Bay repeats the [black background](https://bench.virtualmatter.ai/phase2/results/v01/01/vm/overview.jpg) and [full guest sea](https://bench.virtualmatter.ai/phase2/results/v01/01/vm/action/landscape-overview.jpg). A separate diagnostic discrepancy affects geometry inspection. The client found all [28 named objects](results/v01/01/vm/client/assigned.csv) but reported no occupied volumes and returned no hits on [73 probes](results/v01/01/vm/client/visible.csv). The [server](results/v01/01/vm/native/parts.csv) reported 28 occupied editable volumes. For each query, expose whether the client can read streamed geometry and whether the region has loaded. Reserve a geometric miss for a query that actually examined a loaded surface.

Report which scene, camera and client produced each image, which sky and water effects were ready, and whether streaming had settled. Expose a guest view alongside the editor preview. Check the same pose in a saved project after reloading. A reviewer should be able to tell from the receipt when the camera omits guest effects. Keep the original frames in the comparison.

Gannet Rock’s [creation diagnostics](results/l01/01/vm/diagnostics.json) also record six guest captures without a game surface, six Lua timeouts and one screenshot timeout. An HTTP 504 leaves the result of a command uncertain. Provide an operation ID and a read-only way to check completion before repeating a call that changes the scene.

## Measurement cautions

A screenshot lookup can fail even when movement worked. In the [third request’s portrait log](results/e03/03/vm/phone/touch.json), the frame after the gesture was unavailable. The release reading showed 2.95 m of displacement and 21.1° of rotation. The following views showed the host app offer, which is an actual accessibility problem. Starting with the next request, the evaluator records a failed lookup and retries the observation once without repeating input. The creator tools and criteria stay frozen.

During request four, both creator sessions reached their time limit. A separate evaluator experienced very slow software rendering while other programs were using the same machine. We retained the incomplete touch and navigation records. We closed two evaluator processes as disk space fell below 500 MB and finished the observations sequentially. The additional runs used the same Chromium version with ANGLE Metal acceleration, unchanged assets and longer waits for browser controls. The original software-rendered phone probe still counts. Compare the [initial portrait](results/e03/04/vm/phone/touch.json), [accelerated portrait](results/e03/04/vm/phone2/touch.json) and [accelerated landscape](results/e03/04/vm/phone3/touch.json). The overlap appeared in the first portrait test but did not recur in the accelerated runs. This merits a controlled replication. It does not show how often real users will see the notice.

Moving people can introduce false alarms in either environment. In E03 request five, the [first clearance check](results/e03/05/three/tunnels/clearance.csv) cast all rays at the end of the walk. Two rays hit something on the approach to the square. A repeat with the same path found [Otto and Ada](results/e03/05/three/timed/last.csv) in the way after the walk. [Sampling while the player moved](results/e03/05/three/timed/timed.csv) found no obstruction on the 194 segments. Check dynamic obstacles at the time of traversal. Preserve both the route and the time of every ray.

The initial lighthouse diagnostic used a local height in a world-space query. The [misplaced rays](construction/cal/landmarks.csv) and [corrected rays](construction/cal/anchored.csv) show why this is a grader issue. In E03 a central wall sample also passed through a window. Verify the submitted placement, visible surface and nearby samples before grading a miss. Use the same rule for a gap between bridge planks in either environment.

At the end of E03, the first paired walk in Bellwater overshot a stop. A fresh observation lost the original set of connected guests before either player moved. The [second walk](results/e03/10/vm/visitors-b/pair.json) used smaller joystick deflections. Both players could see each other move, and the two counters went from zero to one to two. The [Val Fiora phone observer](results/e03/10/three/phone/touch.json) timed out trying to locate the landscape reset button. The [second test](results/e03/10/three/action/touch.json) found the control and returned to the start in both orientations. Log input, connection changes and observation failures separately. Neither follow-up required a creator repair.

Successive E03 states use the same continuous creator conversations. They contribute one developing project per environment. The platform did not receive any of the suggested product fixes during these requests. A future intervention needs a new registration.
