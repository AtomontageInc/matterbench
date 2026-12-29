# Phase 2

MatterBench compares how many requested features work in worlds built with the same model, creative brief and time limit. Atomontage develops Virtual Matter and sponsors the comparison with Three.js.

[Findings by setup](STATUS.md) · [Filter scene trials](https://bench.virtualmatter.ai/phase2/benchmarks/scene/) · [Five benchmark families and measurement fields](FAMILIES.md) · [Indexed documentation and capture controls](indexed/DESIGN.md)

Registration 03 supplies the shared briefs and checks. The first four comparisons retain their original creator inputs. The five fresh comparisons have a separately recorded tooling extension. Compare documentation variants within Virtual Matter on the same brief. Differences across environments include language, libraries, hosting and starter files.

## Check the evidence in a minute

From a clean Git clone with Python 3.12, run the following command at the repository root.

```sh
python3 -I phase2/verify.py
```

The verifier uses the standard library and no network. It compares the files in all three registrations to their frozen SHA-256 values, checks the creative prompts and task order, reads every listed calibration artifact and validates each member of both generated source archives. It independently recomputes rotation and stair support from the recorded observations.

| Lighthouse C01 | Virtual Matter | Three.js |
|---|---:|---:|
| Creator wall time | 29m 32s | 29m 36s |
| Returned output tokens | 47,381 | 55,448 |
| Measured angular speed | 21.20°/s | 24.06°/s |
| Stair samples with support within 30 cm | 48 of 48 | 48 of 48 |

**Play with touch controls** · [Eider Light](https://play.virtualmatter.ai/p/matterbench-eider-light-touch-uirkj50t) · [Vesper Light](https://bench.virtualmatter.ai/generated/vesper-touch/)

Tap the scene, hold the left stick to walk and swipe on the right to turn. These player editions add controls after calibration. Measurements and source archives refer to the unmodified originals.

[Original Eider Light](https://play.virtualmatter.ai/p/matterbench-lighthouse-c01-g9wl86y5) · [Original Vesper Light](https://bench.virtualmatter.ai/generated/vesper-light/) · [Compare six views and inspect failures](https://bench.virtualmatter.ai/phase2/calibration/)

The hosted test applied movement inputs to an independent walker using the submitted Lua movement code. We separately opened the game as a guest. The browser test drove a continuous keyboard route. Its first attempt missed a turn and one geometry test encountered a billboard. The inspection used the same saved build throughout. The verifier reports the height change from spawn to the gallery, which includes the approach as well as the climb. These checks do not determine artistic preference or test every possible route.

## Compare engine releases

Run `python3 -I phase2/releases.py` to check the engine commit and web build at every published checkpoint in the native comparison. See [rerunning on another release](RELEASES.md) for the controls, setup receipts and a comparison with an optional new Three.js run.

## Which registration to use

Start with [registration 03](registration-voxel/PROTOCOL.md). Both creators receive the same creative request and phone controls. Each also receives an explicit [construction rule](registration-voxel/medium.py) for its environment on every request. Virtual Matter uses native Vox operations to make editable physical content. Three.js uses editable scene geometry. Normal controls, lighting and non-solid effects remain available. Judge play, touch and construction separately. A failure to build in the assigned medium prevents a complete pass. Keep the attempt in the comparison.

We made this change after inspecting two earlier towns. Larkwater and Bellwater both created buildings with triangles in the Virtual Matter editor. Neither older condition required voxels. The [desktop trial](registration/PROTOCOL.md) stopped after four E01 requests when the touch requirement arrived. The [mobile trial](registration-mobile/PROTOCOL.md) stopped at four E02 requests when we received the voxel requirement. We preserve all sixteen submissions and their original criteria separately. Fresh towns start at E03.

## Taking Virtual Matter screenshots

[Allow two seconds for level of detail](CAPTURE.md) at the final camera pose. The guide covers the standalone script, live guests and creator tools for a new condition. Keep original timing records and registered trials intact.

## Check how the worlds were built

Run `python3 -I phase2/check_construction.py` from the repository root. It reads the [recorded controls](construction/index.json), compares the house coordinates with their original plans and verifies the reported ray counts and volume bounds. Read the [source inspection and probe evidence](https://bench.virtualmatter.ai/phase2/voxel/#evidence) before interpreting them. Five vertical rays per house site gave 0/25 voxel hits for Larkwater and 0/25 for Bellwater in E02. Eider Light returned 17/17 editable object hits. These are three diagnostic examples, excluded from registration 03. The initial lighthouse coordinates missed a 40 m offset. Both the misplaced and corrected probes are retained.

The two earlier town scripts draw indexed triangles. A ray miss by itself could just mean a bad sample. An occupied volume alone can also belong to a starter object. Check the submitted source and the actual visible layout, including all client-side content and effects. New samples need their own measured coordinates. The [E02 timeline](https://bench.virtualmatter.ai/phase2/results/e02/) includes the second town pair's phone tests and all four checkpoints.

## Recheck Bellwater E03 and Val Fiora

[Open request one](https://bench.virtualmatter.ai/phase2/results/e03/#stage-1). The new Virtual Matter agent independently chose a similar name to the earlier town. E03 used 25 occupied editable volumes under the town root. All five house sites gave five vertical voxel hits each well above ground. Eight initial side rays missed. All 20 wall samples flanking the window openings hit editable voxels. Inspect the [measurements](results/e03/01/vm/native/) and the [matching Three.js tables](results/e03/01/three/native/). Look at both the source and the visible client before interpreting a ray. A polyhedron used as a Vox brush deposits real voxels.

The initial scores were 3/4 and 4/4. Both worlds passed houses, walking and native construction. The host’s app offer covered the joystick after reset on the Virtual Matter side. The two-finger movement test itself worked. Each later request receives a new check, including the medium and all previous requirements.

[Request three](https://bench.virtualmatter.ai/phase2/results/e03/#stage-3) adds a tunnel network. Select **Tunnels** to look inside. Run `python3 -I phase2/landmarks.py e03 --turn 3` to check the ray arithmetic in both arms. For Bellwater it also joins the [movement samples](results/e03/03/vm/routes/underground.csv) to the server probes by position and segment, then recalculates support. Of 480 positions from the bridge to the cellars, 477 had direct support within 30 cm. All 309 below y = 0 m had support. The three misses were between bridge planks. The [adjacent probes](results/e03/03/vm/routes/near-underground-0.csv) found nearby support.

The [ceiling and side probes](results/e03/03/vm/routes/roof.csv) should hit the gallery. The [head-height path](results/e03/03/vm/routes/clearance.csv) should be clear. In Val Fiora the underground meshes are hidden from the spawn view. See the [second clearance scan](results/e03/03/three/eyeinside/clearance.csv) made near the weaver with the underground geometry present. These scripts inspect recorded readings. For a live reproduction, use the generated source and developer tools on your own resources.

[Request four](https://bench.virtualmatter.ai/phase2/results/e03/#stage-4) tests a train. Run `python3 -I phase2/landmarks.py e03 --turn 4` to compare each passenger with a moving vehicle. Bellwater uses a client-side voxel transform and a local timetable. Val Fiora moves the coach with a Three.js group. Vehicle motion is independent of the camera position in the measurements. The two track directions and lengths differ. Additional distance beyond 8 m earns no additional credit. Look at the actions, boarding frames and rendered rides before trusting a numerical result.

[Request five](https://bench.virtualmatter.ai/phase2/results/e03/#stage-5) adds moving residents. Run `python3 -I phase2/landmarks.py e03 --turn 5` to measure horizontal motion. For Bellwater, match each [observed body part](results/e03/05/vm/residents/people.csv) by name to the [server inventory](results/e03/05/vm/native/parts.csv). The guest receives transforms and volume references. The server confirms that the volumes contain editable voxels. All eight parts on each of four residents matched. Active objects can be out of view, so inspect the images too. Val Fiora uses a separate ray test on the rendered character geometry. The sample times differ. A span is a distance between observed positions, never an estimate of travel speed.

[Request six](https://bench.virtualmatter.ai/phase2/results/e03/#stage-6) tests lighting. Select Day and Night on the timeline. Run `python3 -I phase2/landmarks.py e03 --turn 6` to check the corresponding image digests, camera poses and live readings in both phone layouts. In Bellwater 63 lamps turned on, then off again. In Val Fiora the sun and sky lights dimmed and recovered. The two apps use different techniques. Comparing the counts of sources as a measure of quality would be misleading.

[Request seven](https://bench.virtualmatter.ai/phase2/results/e03/#stage-7) tests a joint objective. Two signed-out guests in Bellwater and two independent browser contexts in Val Fiora reached the same three totals. Both players started at 0/2. One collected the Sun and the other collected the Moon. Each saw the score change to 1/2 and then 2/2. These measurements cover the shared hunt. Seeing the other player move is a separate check on the ninth request.

[Request eight](https://bench.virtualmatter.ai/phase2/results/e03/#stage-8) adds a district. Run `python3 -I phase2/landmarks.py e03 --turn 8` to remeasure the walks. In Bellwater a separate actor using the submitted movement routine followed an 81.67 m route into the Sail Loft, Smokehouse and Gannet Light. In Val Fiora the keyboard-controlled camera travelled 69.85 m into the foundry, pottery and lantern shop. These are lengths of the routes we tried. The length of a walk is not a quality score.

[Request nine](https://bench.virtualmatter.ai/phase2/results/e03/#stage-9) asks whether independent players can see each other move. Select **Sun**, **Moon** and **Ahead**. In each town one player walked to two stops while the other watched. Then the players swapped roles. Run `python3 -I phase2/landmarks.py e03 --turn 9` to check each visitor’s position against the coordinates received and displayed on the other screen. Both towns agreed within 1 mm at the four stops. This comparison excludes the overlap at spawn. It measures agreement after movement, so it cannot tell you the network delay. Look at the images for occlusion by other characters.

[The last request](https://bench.virtualmatter.ai/phase2/results/e03/#stage-10) adds a festival to both towns. Run `python3 -I phase2/landmarks.py e03 --turn 10` to recheck the decorations and earlier features. Five rays hit Bellwater’s Daybreak balloon, reaching a world height of 21.76 m. In Val Fiora the highest hits on Marigold and Bluebell were 32.44 and 35.42 m. Look at the adjacent hits on the Moon collectible in each world. A single missed ray would give a misleading answer.

Both towns kept all previously verified checks through the tenth request. Bellwater finished with 14 of 15 functional checks and Val Fiora with 15 of 15. Bellwater’s hosted app offer still obscured the walking control in an emulated phone test. These are two projects. Their ten successive states share the same creators and starting work. The [blind visual comparison](https://bench.virtualmatter.ai/phase2/review/e03/) asks a separate question about the finish.

### Replay both sides of the hunt

Run `python3 -I phase2/landmarks.py e03 --turn 7` to inspect the paired readings for each world offline. Download the [Val Fiora snapshot](https://bench.virtualmatter.ai/phase2/results/e03/07/three/source.zip) and replay the recorded touches from the repository root with the [development environment](../AGENTS.md#first-ten-minutes) active.

```sh
curl -fL https://bench.virtualmatter.ai/phase2/results/e03/07/three/source.zip -o hunt.zip
python -I phase2/play_hunt.py --archive hunt.zip --check-only
python -I phase2/play_hunt.py --archive hunt.zip
```

The first command after the download verifies the checksums without running the world. The second runs the archived game in two disposable Chromium contexts with the original local relay. It uses a controlled frame clock and real messages. It compares five pairs of observations, including the score, roles, prizes and positions. The published static player has no relay. Its **Pass device** option lets one person try both parts of the hunt.

To replay the view of a moving partner, use the matching code and event record. This version checks nine stops, including the other player’s position, active geometry and visibility at each of the four additional stops. The replay tolerates 10 cm of positioning variation between runs. The measured errors in `landmarks.py` compare clients within the original run.

```sh
curl -fL https://bench.virtualmatter.ai/phase2/results/e03/09/three/source.zip -o visitors.zip
python -I phase2/play_hunt.py --turn 9 --archive visitors.zip --check-only
python -I phase2/play_hunt.py --turn 9 --archive visitors.zip
```

Use the final archive to see whether both participants can still finish the hunt after the festival changes.

```sh
curl -fL https://bench.virtualmatter.ai/phase2/results/e03/10/three/source.zip -o festival.zip
python -I phase2/play_hunt.py --turn 10 --archive festival.zip --check-only
python -I phase2/play_hunt.py --turn 10 --archive festival.zip
```

The paired interaction check used Chromium with ANGLE Metal on an Apple silicon Mac. To request that backend on macOS, add `--metal`. If WebGL is unavailable, try `--software`. To control the players yourself, install the full browser with `python -m playwright install chromium` and use `--interactive` in a graphical session. Repeating the hosted run requires a separate authorized editor, the matching runtime and two guests. The public Virtual Matter link can advance beyond this checkpoint.

### When did both versions become public?

Run `python3 -I phase2/publication.py`. The [release records](publication.csv) pair each result checksum with the UTC second when our deployment command first returned success for the comparison and its release manifest checksum. The first town took about 38 minutes from the initial request to that shared release. Roughly eight minutes followed the end of creation. This interval includes review, packaging and publication. Edge caches can take longer. These timestamps are maintainer observations. A player link alone does not demonstrate successful execution.

The independent clocks for each request can overlap the publication of an earlier request. Do not sum those elapsed times to estimate model work. The Virtual Matter guest link may already have been accessible and continues to serve the latest state. Each Three.js player uses the archived version shown. Use the original snapshots to check past observations.

### Inspect a recorded walk or beam

[Route measurements](routes.py) are independent of any model or engine. With a saved CSV, run `python3 -I phase2/routes.py METHOD observations.csv`. Choose `walk` for controller positions in metres (`x,y,z`), `support` for paired foot and surface heights (`x,foot_y,z,hit_y`, with a blank for a missed ray) or `spin` for measured horizontal directions (`seconds,dx,dz`). Use a continuous interval of game time for the beam and sample frequently enough to avoid a half-turn between observations. Net and total rotation are reported separately, so a light swinging back and forth can be distinguished from continuous rotation. Record any time scaling and whether the measurement came from the beam itself or a related transform.

For a gallery walk, use `python3 -I phase2/routes.py circle gallery.csv --center 0 0` with the measured X and Z coordinates of the tower axis. Use only the outdoor portion of the route. A half circuit followed by the same path back covers 360° of travel, but its net angle is zero. Check the radius, height, distance from the endpoint to the start, and gaps between observations. For support, `supported_path` checks the sample frame IDs and coordinates against the recorded walk before comparing the height differences.

The [tests](../tests/test_phase2_routes.py) include the original calibration traces. Both stair samples have 48 distinct positions. At every one, a ray reached a surface within 30 cm of the controller’s estimated feet. The same test recalculates both beam speeds. These numbers alone cannot show whether a character can walk up the stairs without hitting a wall. Inspect the controls, trajectory, nearby geometry and visual record.

### Recheck Gannet Rock and Kestrel Head

Open [the first scored lighthouse pair](https://bench.virtualmatter.ai/phase2/results/l01/) and run `python3 -I phase2/audit_lighthouse.py` from the repository root. The script checks the hashes of the readings it uses. It compares each set of 48 stair probes with positions sampled along the recorded ascent and measures the outdoor circuit around each tower. Both towers stand on the vertical axis through (0, 0). The measurements use the final stretch after the controller reaches a radius of 3.45 m on the upper floor. They include every point from there to the end of the circuit.

- In Gannet Rock, walk straight from the pier and keep pushing to climb. A separate actor used the submitted controller to trace the whole route at 60 updates per second. A player also climbed from the pier with the touch pad in each emulated orientation. Check the [original misses](results/l01/01/vm/climb/stairs-support.csv), [closer probes](results/l01/01/vm/treads/gaps.csv) and [tread centres](results/l01/01/vm/treads/centers-support.csv). A ray missed at three out of 48 positions. The nearest supported samples bracketing each miss were 7 cm apart. All 108 treads had support at their individual centres. A guided controller can cross a seam like this. A controller driven by gravity might behave differently.
- In Kestrel Head, follow the path to the tower, step inside and choose **Climb stairs**. The browser hides two middle stair sections when the camera is high up. Rechecking [from the balcony](results/l01/01/three/climb/stairs-support.csv) found only 23 hits. Checking [during the ascent](results/l01/01/three/climb/flight-support.csv) found support within 30 cm at all 48 positions. The [measurement batches](results/l01/01/three/climb/flights.json) specify when each set of rays ran.
- Compare the [server spotlight](results/l01/01/vm/native/spin.csv) with the [rendered beam](results/l01/01/three/climb/spin.csv). Gannet Rock turns a light. Kestrel Head moves a translucent cone around the lantern and rotates its reflector. Both exceeded the 15°/s requirement. The different observation durations do not measure display smoothness.

### Recheck Saltwick Sound and Gannet Rock

The [second lighthouse pair](https://bench.virtualmatter.ai/phase2/results/l02/) uses the new capture timing and the original documentation. Run `python3 -I phase2/audit_beacons.py`. This time the Three.js creator chose the same name as the earlier Virtual Matter tower. Use the pair number and environment to identify a world.

- In Saltwick Sound, hold forward from the pier. The [signed-out desktop guest](results/l02/01/vm/guest/touch.json) and [two emulated phone layouts](results/l02/01/vm/action/touch.json) reached the balcony. A separate actor walked the [complete circuit](results/l02/01/vm/climb/gallery.csv). The player follows a guided spiral. All 48 stair samples and 96 tread centres had support. The host app offer obscured the walking pad in both software-rendered phone layouts.
- In Gannet Rock, walk up the curved path, climb and turn onto the balcony. In [the first walk](results/l02/01/three/climb/positions.csv), a backward step near the rear rail sent the camera 3.27 m to the top of the stairs between frames 253 and 254. [The next walk](results/l02/01/three/circuit/positions.csv) turned to face each waypoint and used forward steps to finish a full lap. The gallery exists and can be walked. Backing up near the rail remains unreliable.
- Compare the [first surfaces](results/l02/01/three/circuit/centers-support.csv) with the [deeper intersections](results/l02/01/three/circuit-layers/tread.csv). Light effects intercepted two of 90 probes more than 30 cm above the expected step. Solid surfaces were within tolerance for all 90 centres. The eye rays intersected nine lamp glows and the rotating cone twice. One probe near the pier missed between boards. The closest supported points in the [5 mm follow-up](results/l02/01/three/circuit-layers/step.csv) were 2 cm apart. The second inspection sampled both paths from the final balcony pose. The moving light had a different angle on the first walk.

### Recheck Eider Light and Kestrel Head

Use `python3 -I phase2/audit_beacons.py l03` for the [third pair](https://bench.virtualmatter.ai/phase2/results/l03/). The Virtual Matter creator had access to the indexed guides. The documentation control for this brief is the Virtual Matter creator in L02. The Three.js creator chose the same name as a previous lighthouse. Identify the world by its slot.

- In Eider Light, hold forward from the pier. The [desktop guest](results/l03/01/vm/guest/touch.json) and [both emulated phones](results/l03/01/vm/action/touch.json) climbed and stepped outside. A [separate actor](results/l03/01/vm/climb/controller.json) used the same movement code to cover a full lap. Check the [80 step centres](results/l03/01/vm/treads/centers-support.csv). For the source check, run the same command with `--results /path/to/complete/phase2/results` where the full evidence includes [the source archive](https://bench.virtualmatter.ai/phase2/results/l03/01/vm/source.zip) and [the walking probe](https://bench.virtualmatter.ai/phase2/results/l03/01/vm/climb/probes/walker.lua). The Git copy checks the source index and says when it cannot compare the bytes. The [changes to the starter](results/l03/01/vm/starter-edits.json) contain only the creator's new lines and the locations of the edits. The starter itself stays outside the archive.
- At one point on the spiral, a red surface fills much of the [guest view](https://bench.virtualmatter.ai/phase2/results/l03/01/vm/guest/desktop-flight-3.jpg). The [clearance check](results/l03/01/vm/sight/views.csv) found no hit in 48 horizontal rays of 35 cm from six measured eye positions. The nearest centre hit was 52 cm ahead. This check is exploratory. The engine's returned hit positions differ by up to 8.04 mm from points calculated using its ranges. We use a 1 cm tolerance for this additional diagnostic. It does not change the recorded route or the stair counts.
- In Kestrel Head, follow the path from the pier to the entrance. The [keyboard walk](results/l03/01/three/climb/positions.csv) followed four turns around the stairs and a full circuit of the balcony. The [second read](results/l03/01/three/climb-layers/head.csv) found eight light glows and two beam crossings along the eye path. None of those ten observations identified a solid wall. There was support at all 96 [tread centres](results/l03/01/three/climb/centers-support.csv).
- Two of 75 approach probes missed in **each** world. Compare the [first Virtual Matter scan](results/l03/01/vm/seams/offsets.csv) with the [wider scan](results/l03/01/vm/section/offsets-0.csv) at 5 mm intervals. Across each opening the nearest supported samples were 16 cm and 8.5 cm apart. The [Three.js pier](results/l03/01/three/climb-layers/step.csv) gave 2 cm in both places. These are sample separations. They bound the local gaps. The two walking controllers crossed them.

### Walk the two fishing villages

Open [Brinewick Bay and Brinebell](https://bench.virtualmatter.ai/phase2/results/v01/) and run `python3 -I phase2/audit_village.py` from the repository root. Start on each pier, cross the compass in the square, then walk into the inn. The viewer also shows the fish counters and the two lofts. Both briefs required at least two accessible interiors.

The script checks file hashes, matches each route point to a camera reading and places each doorway in the building’s own coordinate system. It looks for a crossing within 80 cm of the door centre and a recorded position more than 80 cm inside. Verify the opening against the wall samples, real input and pictures. A crossing of a mathematical plane alone can pass through a wall.

- **Brinewick Bay** had five accessible buildings. The [desktop walk](results/v01/01/vm/guest/positions.csv) covered 158.47 m along 28 recorded stops. On the way to the bakery the player overshot the turn, entered the inn a second time and backed out. That is still one distinct inn. The only downward misses were on the pier, one at the stops and two in 248 extra probes along the route. The closest supported points across those misses were 19 to 20 cm apart on a 1 cm grid. The controller carried the player across. The [server](results/v01/01/vm/native/inventory.json) reported 28 occupied editable volumes. The [guest](results/v01/01/vm/client/summary.json) exposed the objects but returned no occupied volumes and no hits on 73 rays. Use the server for the surface measurements.
- **Brinebell** had four accessible buildings. The [keyboard route](results/v01/01/three/walk/positions.csv) reached the closed lighthouse door on the fifth approach. Eight of 425 downward probes first hit foliage above the player’s feet at three locations. The [deeper readings](results/v01/01/three/layers/layers.csv) found a surface within 30 cm underneath each. The same eight first hits remained with all four room groups visible. An [inland route](results/v01/01/three/east/positions.csv) to the same door had 111 of 111 first hits within 30 cm.

Both original routes had clear eye-level segments between sampled positions. One samples a hosted guest after input, the other a browser with controlled animation time. Neither route tests all possible paths or gives a comparable frame rate. The [original portrait tap](https://bench.virtualmatter.ai/phase2/results/v01/01/vm/phone/portrait-reset.jpg) left Brinewick Bay in the aerial view. Both accelerated touch walks reached the inn and reset in each orientation. The original obstruction remains in the score.

### Check Gullhaven in both environments

The two [V02 creators](https://bench.virtualmatter.ai/phase2/results/v02/) independently named their fishing village Gullhaven. Run `python3 -I phase2/audit_gullhaven.py` from the repository root. Read the [indexed condition](indexed/DESIGN.md) before comparing these results with V01.

- **Virtual Matter** verified nine of ten requirements. The [first walk](results/v02/01/vm/guest/positions.csv) had one eye-level obstruction. A detour stopped beside the lighthouse. The [third approach](results/v02/01/vm/bend/positions.csv) reached the closed door. Both accelerated phone checks passed. In the [standard browser](results/v02/01/vm/plain/touch.json), the host’s app offer covered Reset in landscape and the overview failed to open in portrait. Touch remains partial.
- **Three.js** verified ten of ten. Fourteen of 342 ground probes returned high first hits near the inn. A [deeper scan](results/v02/01/three/layers/layers.csv) found paving below all fourteen. The keyboard and both touch layouts activated the bell and changed its angle. We did not measure audibility.

### Recheck Skerry and Brinewick

The [third Fishing Village comparison](https://bench.virtualmatter.ai/phase2/results/v03/) uses the original documentation with the same two-second capture rule as V02. Run `python3 -I phase2/audit_inlet.py` from the repository root to check the boats, structures, door crossings, floor samples, pier gaps and changes of view. This uses the saved measurements and verifies their digests.

- In Virtual Matter the first guest walked 112.62 m from the pier to five entrances and crossed into four rooms. Two eye segments met foliage. On the [second walk](results/v03/01/vm/orchard/positions.csv) the player passed east of the canopy to connect the fishery and pilot’s house. No eye segments hit. The [plank scans](results/v03/01/vm/planks/locations.json) find supporting samples 10–20 cm apart around first-route misses. Those separations are bounds from the probe spacing. The controller handles movement separately. The creator reached the time limit. Its saved world opened for new guests. The [Ocean change](results/v03/01/vm/starter-edits.json) records the generated replacement line and hashes for the starter script.
- In Three.js the first walk stopped at the bench near Rose Tea. Three eye segments met geometry near the net loft. The [second route](results/v03/01/three/lane/positions.csv) reached the five entrances and entered two rooms with 366/366 low surface readings and no eye hits. The [portrait](results/v03/01/three/touch-portrait/route.csv) and [landscape](results/v03/01/three/touch-landscape/route.csv) touch walks entered both rooms independently. These are emulated layouts.
- **Correction to the initial review.** The [archived building note](results/v03/01/three/result.json) overstated the number of hits at the Three.js tower by two. The [measurements](results/v03/01/three/walk/landmarks.csv) show 11/11 for each of the four houses and 9/11 for the tower. The two rays beside the tower door stop 3.05 mm outside the circular cross-section of the lowest tapered cylinder. All five roof and four side probes hit. The five-building decision and score stand. The [correction](REVIEW_NOTES.json) is keyed to the original text, outcome and evidence checksum.

### Inspect the earlier evidence

The [hosted engine incident](results/e03/04/vm/recovery.json) and [browser creator’s route failures](results/e03/04/three/recovery.json) both happened before handoff. Both sessions hit the time limit. Counts from the last received usage events may be incomplete. The evaluator kept the initial software-rendered readings, then used the same Chromium version with ANGLE Metal for additional checks. See [engineering observations](ENGINEERING.md) for what was retried and why.

```sh
python3 -I phase2/audit_results.py --partial
python3 -I phase2/landmarks.py e03 --turn 1
python3 -I phase2/compare.py --partial --out tables
```

Run these offline from the repository root. `landmarks.py` checks source hashes, ray coordinates and hit distances. Its table reports world-space heights. Inspect `homes.json` and `native/parts.csv` for the first town’s coordinates. Restarting a world and running new queries is a separate reproduction. For the original source, images and runnable observations, fetch the complete package into a new directory.

```sh
python3 -I phase2/fetch_pair.py e03 --out evidence-e03
python3 -I phase2/audit_results.py e03 --results evidence-e03 --full --partial
python3 -I phase2/landmarks.py e03 --results evidence-e03
```

The tables distinguish complete creations from intermediate requests. `--partial` permits an unfinished town in the requests table and keeps it out of the creations table until all ten states exist. One missed feature still counts against a finished creation. The tool time column is the union of timed actions. Category times can overlap. A change after inspection is a sequence of edit, inspection and further change. It may be a debugging cycle or creative iteration. Unknown token counts remain empty. A missing final usage report can make the last measurement a lower bound.

Read the [engineering observations](ENGINEERING.md) for user-facing failures, tools that would make them easier to diagnose and proposed follow-up comparisons.

## Recheck Brindle Vale and Alderbeck

[Request one](https://bench.virtualmatter.ai/phase2/results/e04/#stage-1) asked for a rural town with five houses and connected roads. Both worlds already had a waterway and a bridge before the next request. Select **Bridge** to compare the starting views, then **Square** for the walk to the fountain.

Run `python3 -I phase2/landmarks.py e04` to recheck the house coordinates and surface heights. Run `python3 -I phase2/audit_town.py` to match the first walks to their recorded camera positions and ground probes. A Brindle Vale guest walked from the wooden bridge to the spring. A separate actor followed the ring road using the submitted movement routine. On the first two Alderbeck routes the player advanced faster than the camera updated. The evaluator repeated the inputs with a wait for rendering and then steered around an obstacle. The script keeps all the early stops. On the completed circuit 13 of 439 first hits were high near low bushes. Shorter rays at those same coordinates reached ground in all 13 cases.

[Request two](https://bench.virtualmatter.ai/phase2/results/e04/#stage-2) is the last saved request before the pause. It adds one western crossing to each world. Use `python3 -I phase2/landmarks.py e04 --turn 2` and select **Bridges** on the page. The Brindle Vale close-up is a posed camera view. Use the movement records to check the crossings. The route script reports the frames on opposite banks and requires consecutive recorded positions within a half metre and inside the deck corridor. The routes use a separate controller in Brindle Vale and keyboard events in Alderbeck. E04 remains outside the completed town counts.

[Request three](https://bench.virtualmatter.ai/phase2/results/e04/#stage-3) resumed both original conversations with their existing tool settings. Each added a tunnel network. Run `python3 -I phase2/landmarks.py e04 --turn 3` and `python3 -I phase2/audit_town.py`. The latter finds trips from measured positions, without using the game’s room names. It checks for a start and finish near different ground-floor rooms and a continuous stretch at least three metres below ground. A step over 65 cm breaks the trace. These are diagnostic distances for these two towns.

In Brindle Vale the reviewer used W on the bridge approach, then steered the guest through the submitted movement routine. This version’s routine uses the active guest even when called on a separate actor. The guest climbed out at the weaver’s house, the botanist’s house and the clockmaker’s shop. All 461 samples had editable ground. The moving eye estimate was within 30 cm at 441 positions. At the other 20, compare the hit to the target level specified by the stairs and landing code. The largest difference was 19.2 cm or less.

In Alderbeck the first walk stopped by the bench and cart. The next walk went around them. It connected Willow Mill, the clock house and the inn, then returned to the clock house. Casting head rays at the end of the walk found two intersections at the mill. In [the doorway check](results/e04/03/three/mill/recheck.json) the same two segments cleared when the player approached and the door swung open. The [first route](results/e04/03/three/passage/positions.csv) and [second route](results/e04/03/three/gallery/positions.csv) are separate observations.

[Request four](https://bench.virtualmatter.ai/phase2/results/e04/#stage-4) added two railways. Select **Station** to see the platforms and **Train ride** for a trip in landscape. Run `python3 -I phase2/audit_trains.py` to check the keyboard, portrait and landscape journeys. Each player boarded, started the train and got off at the other stop. Passenger and vehicle travelled 15 m in Brindle Vale and 16.7 m in Alderbeck in all three runs. Both phone layouts also allowed a player to summon the empty train.

In Brindle Vale the guest measures the passenger and the moving voxel object at boarding, during travel and at arrival. A guest screenshot precedes the state query, so the distance on screen can lag the reading. The first path to the second stop met a fence. The [walkability map](results/e04/04/vm/platforms/walkable.json) helped the reviewer find a route around it. In Alderbeck the observer matches actor positions against the rendered train transform across 130 onboard samples per run. A local disk error interrupted the first real-time landscape control check. The separate replay retains both layouts. These are emulated phones.

[Request five](https://bench.virtualmatter.ai/phase2/results/e04/#stage-5) added residents. Select **People** and the later view to compare the same bridge cameras. Run `python3 -I phase2/audit_residents.py` to check the individual tracks and the change in distance between residents. In Brindle Vale the guest sampled ten moving voxel parts each on Nell, Bram and Ida at 14 instants over 95.27 game seconds. Inspect the [jacket and limb positions](results/e04/05/vm/residents/people.csv) alongside the images. An active voxel can be out of view. In Alderbeck the observer followed four people at 21 instants over 46.75 game seconds. The [sightline test](https://bench.virtualmatter.ai/phase2/results/e04/05/three/residents/observer.js) checks that the first opaque surface belongs to the character. The clocks and tests differ between builds. Neither count includes a dog.

On the Brindle Vale bridge walk, one ground probe hit high and four head probes hit editable volumes. Three more head probes hit above the approach to the cellars. The [server repeats](results/e04/05/vm/clearance/replay.csv) cover all eight segments at 34 instants. Honeystone supported the foot position. Every head segment was clear at least once. The repeated probes identify moving volumes by name when present. The original probes recorded no names, so their exact causes remain uncertain.

The original Alderbeck walk had [four high readings](results/e04/05/three/cross/floor-support.csv) near the square. A second walk [repeated the probes](results/e04/05/three/square/recheck.csv). All four hit the same faces on Bramble, the sheepdog, within 0.1 mm of the original heights. Each ray also hit paving below the dog. Before and after the crossing, the dog was clear of all four rays. The first measurements remain in the report from `python3 -I phase2/audit_town.py`. The output separates those hits from the supporting surface found on replay.

[Request six](https://bench.virtualmatter.ai/phase2/results/e04/#stage-6-night) asked for a switch between day and night. In the gallery, select **Day**, **Night** and **Return** to see a fixed view from each bridge. **Walk** shows the next trip toward the square. The workspace ran out of credits during both turns. The [Virtual Matter session](results/e04/06/vm/result.json) ended after 347.04 seconds and the [Three.js session](results/e04/06/three/result.json) after 369.234 seconds. Each had ten minutes available. Neither returned final token totals. The recorded updates are lower bounds. We kept both saved submissions. Neither creator received another attempt.

Run `python3 -I phase2/audit_lighting.py` to match the taps, poses, frame hashes and source intensities. It also checks the earlier E03 sequence and the E04 night walks. Both E04 players moved more than eight metres in the dark in each emulated layout. Active lamps and sunlight intensity use different units. Even the central brightness of an image can rise at night if a lamp is in the middle of the frame.

Alderbeck retained [both crossings](results/e04/06/three/cross/positions.csv). All 27 channel probes hit the [river geometry](results/e04/06/three/cross/crossings.csv), but the [fragment shader](results/e04/06/three/water/diagnostic.json) used two undeclared fog parameters. The [WebGL readings](results/e04/06/three/water/gl.json) distinguish the broken river surface from the working ripple layer. The combined river and bridges requirement is partial. In the square, a [repeat walk](results/e04/06/three/square/recheck.csv) found paving beneath the dog at five positions. Four heights matched within 0.1 mm. Frame 116 differed by 2.12 mm. The route audit reports each difference separately.

The evaluator ran out of disk space while recording the [first Brindle Vale keyboard check](results/e04/06/vm/keyboard-incomplete/touch.json). The [second check](results/e04/06/vm/keyboard/touch.json) used the same saved creation and a new visitor. Neither check changed the creator’s submission.

### Replay the Alderbeck hunt

[Request seven](https://bench.virtualmatter.ai/phase2/results/e04/#stage-7-together) gave the two players different roles. Select **Roles**, **First**, **Together** and **Again**. In each town the first player found the Sun. The other player's screen already showed 1/2 before they took the Moon. The first screen then showed 2/2. Both pieces moved to the fountain. The [Brindle Vale guests](results/e04/07/vm/hunt-b/pair.json) swapped roles after a single restart. The [Alderbeck players](results/e04/07/three/hunt-c/pair.json) kept their roles after voting together.

Run `python3 -I phase2/audit_hunt.py` to match joystick approaches, touch positions, roles, visible scores and the two inventories in each game. These are separate Chromium sessions in portrait and landscape emulation. The two samples in each pair are sequential. The tests establish agreement at the measured stops. They do not measure physical phone performance or network delay.

The Brindle Vale creator reached the ten-minute limit. A full local disk interrupted the first project download and the first attempt to observe two guests. The [two downloads](results/e04/07/vm/fetch-review.json) contain the same game script. The second includes the missing terrain, with different project metadata and autosaved scene. The reviewer repeated the guest test. Low storage also interrupted the [landscape walk](results/e04/07/vm/halt-incomplete/touch.json) to call the train, so the [railway checks](results/e04/07/vm/halt/touch.json) used fresh guests. In Alderbeck the first pair stopped when the evaluator could not load its measurement module. A second pair stopped short of an evaluator waypoint. Those records remain separate from the complete observations. No creator repeated the request.

Alderbeck's [river programs](results/e04/07/three/water/gl.json) both linked in all four views. The player crossed both bridges. The combined requirement recovered after the [failure in request six](results/e04/06/three/water/diagnostic.json). In the square, four [floor checks](results/e04/07/three/cross/floor-support.csv) hit high. A second walk found the [dog above the paving](results/e04/07/three/square/recheck.csv) at those coordinates. Two face indices differed and the largest height change was 12.36 mm. Only the replay identifies the dog. Run `python3 -I phase2/audit_town.py` for the individual discrepancies.

The public Three.js player has no shared room. For a fresh two-player replay of this request, review the [Alderbeck source](https://bench.virtualmatter.ai/phase2/results/e04/07/three/source.zip) and use the registered local relay. The last command opens two windows for manual play.

```sh
curl -fL https://bench.virtualmatter.ai/phase2/results/e04/07/three/source.zip -o alderbeck-07.zip
python -I phase2/play_hunt.py --slot e04 --archive alderbeck-07.zip --check-only
python -I phase2/play_hunt.py --slot e04 --archive alderbeck-07.zip
python -I phase2/play_hunt.py --slot e04 --archive alderbeck-07.zip --interactive
```

### Walk to Windmill Fair and Copper Row

[Request eight](https://bench.virtualmatter.ai/phase2/results/e04/#stage-8-district) adds three buildings west of the spring in Brindle Vale and four east of the fountain in Alderbeck. Both creators used the full ten minutes. Both saved builds kept 12 of 12 earlier checks. The new district raised each total to 13 of 13.

In Brindle Vale the guest followed the [original movement routine](results/e04/08/vm/district/positions.csv) for 86.41 m. Two of 246 ground probes hit high surfaces. At those two points, [68 later readings](results/e04/08/vm/district-check/replay.csv) found ground 53 times and a passing dog 15 times. The initial probes did not identify objects. One of 33 building probes missed the shop front. [Additional samples](results/e04/08/vm/counters/counter.csv) found an opening above the counter. The [guest and server](ENGINEERING.md#separate-missing-data-from-empty-geometry) give different answers about voxel data availability.

The [87.76 m keyboard route](results/e04/08/three/district/positions.csv) in Alderbeck reached all four buildings. The first inspection, after the walk, found ten eye-level intersections and five high ground hits. A [replay at the corresponding animation frames](results/e04/08/three/street/intersections.json) found support at all five points. Nine intersections were at doors that opened as the player approached. The [remaining hit](https://bench.virtualmatter.ai/phase2/results/e04/#stage-8-signs) came from the Copper Row sign. Another [approach](results/e04/08/three/sidewalk/positions.csv) clipped the sign, the [next one](results/e04/08/three/sidewalk-b/positions.csv) stopped short and the [45.47 m walk](results/e04/08/three/sidewalk-c/positions.csv) reached the district with all 242 eye-level segments clear. The connection is verified. The sign still clips on two paths.

Run `python3 -I phase2/audit_district.py` to recheck the movement, building samples, moving sails and phone map. To replay the hunt with the [request eight archive](https://bench.virtualmatter.ai/phase2/results/e04/08/three/source.zip), pass `--slot e04 --turn 8` to `phase2/play_hunt.py`. The [published request count](https://bench.virtualmatter.ai/phase2/benchmarks/scene/#progress) opens all nine comparisons.

### Follow a second player

Open [request nine](https://bench.virtualmatter.ai/phase2/results/e04/#stage-9-partner) and select **Partner**. The player in landscape holds still while the player in portrait walks. Choose **Across** to see the next stop, then **Moon** and **Ahead** to switch to the other player’s view. The published Three.js player runs solo.

Run `python3 -I phase2/audit_visitors.py` from the repository root to recheck the movement inputs, role assignments, distance travelled by each player and the positions the other client received and displayed. Each stop has a pair of views. The horizontal comparison uses the guest jacket in Brindle Vale and the character root in Alderbeck. Inspect the paired views for occlusion. The two cameras were read successively, so these checks cannot measure network delay. Both phone layouts ran in Chromium emulation.

Use `python3 -I phase2/audit_hunt.py` to recheck who tapped each pickup and how the two scores changed. **Reproduce this version** links to the [Brindle Vale readings](results/e04/09/vm/hunt/pair.json) and [Alderbeck readings](results/e04/09/three/hunt/pair.json). The [Brindle Vale samples](results/e04/09/vm/crest-check/replay.csv) also name the moving bodies that the rays struck. The same nine rays struck the Sun nine times and the crescent Moon two to four times at each of ten additional observations.

Select [Trains](https://bench.virtualmatter.ai/phase2/results/e04/#stage-9-trains). In a separate check, both players boarded at the same station. Only the first player pressed Start. In [Brindle Vale](results/e04/09/vm/trains/pair.json) that player travelled 15 m. The second player received the new position but stayed at Brindle Station until they pressed Start too. In [Alderbeck](results/e04/09/three/wave/pair.json), the first player started a 16.7 m ride for both passengers, then the second started the return. We also checked that tapping Wave on either phone changed the corresponding shoulder and elbow angles on the other screen. These supplementary tests do not add points.

A local disk error stopped the Brindle Vale recorder after both players reached 2/2. All 20 images through the completed round match the first [guest log](results/e04/09/vm/hunt/guest.json). The first player’s later view at the spring is preserved too. The [separate replay check](results/e04/09/vm/replay/pair.json) used two fresh guests and the same build. The recorder ran out of space again after the starting views, before the first pickup. We could verify the original shared score. The optional Play again action remains unverified in this build. The ordinary Reset control worked in both layouts.

To run the Alderbeck check, review the [archived source](https://bench.virtualmatter.ai/phase2/results/e04/09/three/source.zip) and use an isolated workspace. The replay starts two Chromium clients with a local copy of the registered room relay. The final command lets you control them.

```sh
curl -fL https://bench.virtualmatter.ai/phase2/results/e04/09/three/source.zip -o alderbeck-09.zip
python -I phase2/play_hunt.py --slot e04 --turn 9 --archive alderbeck-09.zip --check-only
python -I phase2/play_hunt.py --slot e04 --turn 9 --archive alderbeck-09.zip
python -I phase2/play_hunt.py --slot e04 --turn 9 --archive alderbeck-09.zip --interactive
```

### Compare the harvest revisions

Open the [unlabelled comparison](https://bench.virtualmatter.ai/phase2/review/e04/) before reading about the changes. It uses the two original arrival views and two original overviews for each town, in shuffled order. The form saves a local ballot. Readers who saw the results or worked on the study can try the interface. Their answers do not count toward the independent panel.

[Request ten](https://bench.virtualmatter.ai/phase2/results/e04/#stage-10) asked the creators to improve the look and feel of their towns and preserve earlier activities. Brindle Vale's creator reached the 600-second cutoff. One guest check found no game surface and a later tap reached a loading screen. The evaluation covers the last saved work and the available usage updates. No final creator message arrived. Alderbeck's creator finished after 588 seconds. Two early preview calls could not find the town object. An automated scene check failed on geometry without an index. The creator updated the check to count vertices on those meshes and ran it again successfully.

Run these commands from the repository root.

```sh
python3 -I phase2/audit_views.py
python3 -I phase2/audit_festival.py
python3 -I phase2/audit_roofs.py
python3 -I phase2/audit_results.py --partial
```

The [view check](audit_views.py) matches the saved camera records to image hashes in the review and the release manifest. In Brindle Vale the camera settings for each regular view match across all ten requests. The recorder waited at least two seconds between the warmup and the saved image at each pose. The E03 records predate these wait receipts. In Three.js the evaluator used the initial view and the Overview control. Those records omit camera coordinates, so identical framing cannot be established from the settings.

The [construction check](audit_festival.py) reads observations taken after both creators stopped. Brindle Vale's clock hands changed direction by about 2.55° and 30.55°. The four ducks each spanned over four metres horizontally between sampled positions. The spans use the greatest separation between four observations of each duck. Four passes over the [same 40 rays](results/e04/10/vm/festival/plan.json) found the dial 47 times and the moving minute hand once. The dog intercepted one paving measurement. The remaining 71 hit the sandstone path. Three layer lookups initially used the wrong name suffix. The [first query](https://bench.virtualmatter.ai/phase2/results/e04/10/vm/festival/probes/layers-0.lua) and the [revision check](results/e04/10/vm/festival/revisions.csv) account for all 14 layers.

In Alderbeck five swallows moved between 39.83 and 40.76 m across the sampled positions. The smallest measured change in a wing angle was 0.23 radians. All ten rays cast at the two [bridge banners](results/e04/10/three/festival/banners.csv) found scene geometry. The [six observations](results/e04/10/three/festival/air.json) also record the visibility flags and positions of 81 leaves by day, 90 fireflies by night and 40 moving puffs of smoke. These measurements establish motion in the scene. The visibility flags alone cannot tell which objects a player could see on screen.

### Check the houses under the new details

The [roof check](audit_roofs.py) repeats the first request's 55 measurements for each town. All five placements matched in each town. The first intersection moved at least 3 cm at five points in Brindle Vale and three in Alderbeck. The 3 cm threshold flags differences for inspection. It does not determine the grade.

* **Brindle Vale.** The five [first hits](results/e04/10/vm/roofs/replay.csv) were 3.1 to 7.8 cm higher. All five struck ridge tiles. Probes starting 16 mm above the old surface still began inside the tiles. [Probes starting 1.6 m below](results/e04/10/vm/interior-check/replay.csv) began inside the named buildings, the apiary, weaver and botanist. A hit at zero distance confirms material at the starting point. The old surface beneath a tile could not be located exactly. Of 30 wall probes, 29 hit the expected building. One started inside an orchard tree. Reversing the same segment found the weaver's wall. The largest difference between a reported hit and the position implied by its ray and distance was 6.58 mm.
* **Alderbeck.** Three rays hit moving chimney smoke 4.11 to 5.17 m above Briar Bakery's original roof. In the first of [three new passes](results/e04/10/three/festival/roofs.json), the geometry, instances and faces matched the earlier final-build measurements. The three smoke positions differed by 2.99 to 7.45 mm. Across the passes, smoke came first on three, three and four rays. The first surface below the smoke, or the nearest hit when there was no smoke, matched the initial build's recorded coordinates in all 165 comparisons. The file retains the full stacks of intersections.

### Repeat the two-player check

In [both final builds](https://bench.virtualmatter.ai/phase2/results/e04/#stage-10-score) each player collected a different token. Both screens showed 0, 1 and 2 in sequence. Two new guests in Brindle Vale could start another round and exchange roles at the fountain. This supplies a new observation for request ten. Request nine's interrupted attempt remains unresolved. In Alderbeck both players voted to play again and both scores returned to zero.

The first extra two-passenger ride stopped when the local recorder ran out of space before boarding. The [first seven events](results/e04/10/vm/trains/guest.json) and four images remain available. On the [same build with fresh guests](results/e04/10/vm/trains-b/pair.json), one player started the train and moved 15 m while the other saw the new position but stayed at the station. The second player reached the same stop after pressing Start too. In [Alderbeck](results/e04/10/three/wave/pair.json) one player started a 16.7 m ride for both passengers, then the other took them back. Run `python3 -I phase2/audit_visitors.py` to check the taps and positions. These extra measurements carry no points.

After reviewing the archive, use a separate workspace for the local Alderbeck replay. The hosted public Three.js page runs without the relay.

```sh
curl -fL https://bench.virtualmatter.ai/phase2/results/e04/10/three/source.zip -o alderbeck-10.zip
python -I phase2/play_hunt.py --slot e04 --turn 10 --archive alderbeck-10.zip --check-only
python -I phase2/play_hunt.py --slot e04 --turn 10 --archive alderbeck-10.zip
python -I phase2/play_hunt.py --slot e04 --turn 10 --archive alderbeck-10.zip --interactive
```

### Check the first indexed town

[Open the players at the bridge](https://bench.virtualmatter.ai/phase2/results/e05/#stage-1-guest). E05 starts a fresh Bellwater in Virtual Matter and Aldersee in Three.js. The earlier Bellwater projects have different sources. The Virtual Matter creator opened the index after 11.50 seconds and the voxel editing guide after 11.53 seconds. [The lookup table](https://bench.virtualmatter.ai/phase2/benchmarks/scene/#guide-use) links each request to its activity. E05 has no matching town with the same setup and the index withheld.

**The first recording ended early on both sides.** Local storage filled during the 1,800-second request. The [Virtual Matter timing receipt](results/e05/01/vm/recovery.json) establishes at least 1,582.7 seconds and the [Three.js timing receipt](results/e05/01/three/recovery.json) at least 1,587.7 seconds. The receipts report the last completed project calls, including a failed editor image. These two `session.json` files use that time for `ended` and the corresponding elapsed time for `duration`. The process exit times, exit codes, token totals and final handoffs are unknown.

We kept the partial streams and the original workspaces. We hashed the files and recovered the missing summaries with the registered scripts. Only complete actions in each stream enter the activity tables. Each project tool recorded one later response that the session recorder missed. The receipts include checksums of the private logs. No one reran the creative request or edited the games. The [three Lua scripts](results/e05/01/vm/verified-mirror.json) matched the editor and an [independent build](results/e05/01/three/clean-rebuild.json) reproduced the two web files.

```sh
python3 -I phase2/audit_results.py e05 --partial
python3 -I phase2/landmarks.py e05 --turn 1
python3 -I phase2/audit_roads.py --turn 1
python3 -I phase2/audit_contacts.py --turn 1
python3 -I phase2/audit_contacts.py --turn 1 --accelerated
```

- **Bellwater** passed three of four checks. The desktop guest walked 16.05 m net to the square. A separate observer initially failed to parse a newline. After correction a simulated walker stopped near the bakery. A route around the corner brought it within 1.63 m of each front door, with nearby support at all 293 samples. [Both attempts are recorded](results/e05/01/vm/road-check.json). The server held 32 active, editable, populated groups. The guest reported empty data in those same groups. The [first-hit table](results/e05/01/vm/native/landmarks.csv) identifies two side hits on bankside scenery. Two clockmaker side probes missed. [Additional probes](results/e05/01/vm/windows/clock.csv) at those openings also found surrounding walls and branches.
- **Aldersee** passed all four. An independent keyboard walk advanced 20.37 m net. A longer keyboard circuit passed all five front doors within 1.52 m, with nearby support at all 236 samples. The [94 building and road probes](results/e05/01/three/walk/landmarks.csv) all hit visible geometry. The [four nearest returns](results/e05/01/three/walk/landmarks-intersections.json) may include faces of the same mesh at the same point. Mesh numbers apply only to that scene traversal.
- **Phone controls** explain the difference. Compare [Portrait](https://bench.virtualmatter.ai/phase2/results/e05/#stage-1-portrait) with [Accelerated](https://bench.virtualmatter.ai/phase2/results/e05/#stage-1-accelerated). In the first portrait test the host showed an app offer over the walking pad. Its page received both contacts. The player received none and stayed in place despite a camera turn. Landscape worked. Both accelerated layouts worked. The first outcome remains partial. In Aldersee both contacts reached the player in both layouts with each renderer. These are emulated phones. The passive listeners observed trusted browser events and scroll offsets. The recorded poses show how the game responded. Neither measurement alone proves complete controls.

### Recheck the E05 river crossings

[Compare the covered bridges](https://bench.virtualmatter.ai/phase2/results/e05/#stage-2-bridges). Both sessions resumed from the interrupted first request. The registration asks for two crossings on one river. Bellwater widened its stream and added Apple Bridge beside the original Mill Bridge. Aldersee added two bridges over a new river while keeping the original crossing over a different stream.

```sh
python3 -I phase2/audit_crossings.py --turn 2
python3 -I phase2/audit_roads.py --turn 2
python3 -I phase2/audit_houses.py --town e05 --json
python3 -I phase2/audit_contacts.py --turn 2
```

- Each **crossing** must run from one marked bank to the other within the deck corridor. The calculation restarts at gaps over half a metre. It reports the first floor hit and eye-level obstructions separately. Inspect the [Bellwater](results/e05/02/vm/cross/decks.json) and [Aldersee](results/e05/02/three/cross/decks.json) coordinates. A controller trace cannot identify a river by itself.
- In **Bellwater** a separate actor crossed both decks with the submitted collision code. A second [keyboard walk](results/e05/02/vm/banks/positions.csv) took a guest across both. The guest poses are farther apart. The interpolated support probes are additional measurements of the surfaces. The observer fetched all server changes, including large files, into an independent clone of the previous verified snapshot, then hashed the entire mirror.
- In **Aldersee** the keyboard walk crossed both new spans. The ground probe at frame 10 missed between planks on the old approach. [Three lines of probes](results/e05/02/three/planks/seams.csv) at 1 mm spacing each missed ten times across the same gap. The source spaces the planks 295 mm apart and makes them 284 mm deep.
- Three first hits on **house fronts** shifted by 24–31 cm in Aldersee. The saved players were reopened for a deeper scan. The same surfaces occur 0.587 m along those rays in [request one](results/e05/02/three/facades/turn-1.json) and [request two](results/e05/02/three/facades/turn-2.json). The first-hit comparison retains all three differences. The extra returns at road frame 157 include the path beneath a higher surface.
- Both players moved and turned with **phone controls**. In Bellwater a host offer covered the pad [after reset](https://bench.virtualmatter.ai/phase2/results/e05/#stage-2-reset). The [marked rectangles](results/e05/02/vm/phone/covered.json) are manual observations of the image. Compare their interiors with the first stick coordinates. No second swipe was attempted after reset.

### Recheck the E05 underground walk

Open the [tunnel comparison](https://bench.virtualmatter.ai/phase2/results/e05/#stage-3-tunnels) to see both routes. Compare [the landing](https://bench.virtualmatter.ai/phase2/results/e05/#stage-3-landing) with [the next turn](https://bench.virtualmatter.ai/phase2/results/e05/#stage-3-turn). Both towns still had two usable crossings.

```sh
python3 -I phase2/audit_passages.py --turn 3
python3 -I phase2/audit_roads.py --turn 3
python3 -I phase2/audit_crossings.py --turn 3
python3 -I phase2/audit_contacts.py --turn 3
python3 -I phase2/audit_contacts.py --turn 3 --accelerated
python3 -I phase2/audit_views.py
```

The [route check](audit_passages.py) counts a room visit inside the surveyed house footprint near its floor. It breaks the trace at any step over 65 cm. It measures horizontal distance while eye height stays below the original terrain plane. Opposing rays sample the space above the camera. Review the stair openings and examine the route alongside the measurements. The arithmetic alone cannot show whether signs are legible or controls are usable.

- **Bellwater** connects the bakery, clockmaker and weaver. A [separate actor](results/e05/03/vm/passage/positions.csv) exercised the submitted movement routine from spawn. Two sections ran about 65 m each with eyes below grade. The actor found overhead cover at 44 of 48 points. All 559 foot probes returned a surface. Three stair samples exceeded 30 cm by less than 2.3 cm.
- A [keyboard guest](results/e05/03/vm/gold/positions.csv) walked from the bridge down the clock tower stairs. Joining distant samples by straight lines crossed the ceiling once near the bottom and gave 32 ground exceptions in 242 interpolated samples. The denser route had no such head-height hit. At the first landing the camera faced a [trim surface](results/e05/03/vm/landing/clearance.csv) about 10 cm ahead horizontally. The guest backed up, turned and continued. The grey frame establishes the obstruction in that view. It cannot establish the rendering cause.
- **Aldersee** connects the bakery, clockmaker and inn. A [keyboard walk](results/e05/03/three/passage/positions.csv) recorded 985 positions. The sections below grade ran 57.30 and 58.27 m and had overhead cover at 46 of 48 points. All foot probes met geometry within 30 cm.
- In the **phone checks** the Bellwater portrait gesture turned without walking. The reviewer ran out of disk space after the landscape player loaded. Keep the [first recording](results/e05/03/vm/phone/touch.json) and [new landscape visit](results/e05/03/vm/phone-resume/touch.json) separate. The second visit moved and turned. In both layouts, five post-reset test points on the walking pad missed the player frame. The accelerated repeats worked. Aldersee worked in both layouts on both renderers. These observations use emulation.

### Recheck the E05 train rides

Open [both railways](https://bench.virtualmatter.ai/phase2/results/e05/#stage-4-train) and try the controls. In Bellwater, turn around on the bridge and climb the station steps. In Aldersee, walk to the fountain, turn right, follow the signs to the jetty and take the stairs on the left. In either town use **E** to board and **E** again to depart, or use the labelled buttons on a phone.

Run the following offline from a repository checkout.

```sh
python3 -I phase2/audit_boarding.py --turn 4
python3 -I phase2/audit_boarding.py --turn 4 --json
python3 -I phase2/audit_coach.py --turn 4
python3 -I phase2/audit_contacts.py --turn 4
python3 -I phase2/audit_contacts.py --turn 4 --accelerated
```

The brief asked for eight metres aboard a moving train. The [calculation](audit_boarding.py) starts after boarding. It breaks a sequence at a missing observation or an exit. For each pair of readings with at least one moving state in the interval, it measures the passenger’s displacement in the train’s direction. It bounds that distance by how far the train moved between the readings. The report shows the largest such distance, the input events and the positions relative to the car. A bend or an unobserved interruption between readings limits what this method can establish.

- **Bellwater** gave a [keyboard guest](results/e05/04/vm/ride/touch.json) a 30.87 m stretch of shared travel. The passenger stayed 58 cm from the coach centre. Ten of the first 14 [wheel probes](results/e05/04/vm/station/initial.csv) hit pines. The [view from the platform side](results/e05/04/vm/axles/initial.csv) found three wheels and the connecting rod. The guest readings include the direction of a driving wheel and the position of the moving rod.
- **Aldersee** carried a [keyboard player](results/e05/04/three/ride/touch.json) 20 m north and 20 m back. Changing cabs at Pine Point shifted the passenger by 4.634 m while the car was stationary. The train supplied no distance for that shift. The external camera also moved independently.
- **Above the railcar**, all 19 first intersections met an overhead wire. The [first walk](results/e05/04/three/summon/touch.json) toward Pine Point met a fence. The [second](results/e05/04/three/summon-b/touch.json) stopped at missed waypoints. On the [third](results/e05/04/three/summon-c/touch.json), the player called the empty car to Pine Point from the platform in both layouts. The initial triangle check indexed visible meshes. A change of view changed those indices. We repeated the third route solely for measurement using the full scene order. The [triangle check](audit_coach.py) now distinguishes the wire from the moving car below it. An empty journey adds nothing to the distance ridden.
- **Phone emulation** covered portrait and landscape in Chromium. A host offer covered Bellwater’s pad after reset and received the swipe toward the station. With graphics acceleration the offer stayed clear on both visits. In Aldersee the first full-strength swipes overshot the reviewer’s bridge waypoint. [Shorter swipes](results/e05/04/three/precise/touch.json) let the player board, start, change views, return and get off in both layouts. [Compare the phone views](https://bench.virtualmatter.ai/phase2/results/e05/#stage-4-reset). No physical phone was used.

### Follow the E05 residents

Start with the paired [street views](https://bench.virtualmatter.ai/phase2/results/e05/#stage-5-people). The brief asks for at least two visible characters moving along paths. Read the [position and sightline checks](audit_people.py) alongside the images. These checks do not assign a grade.

```sh
python3 -I phase2/audit_people.py --turn 5
python3 -I phase2/audit_people.py --turn 5 --json
python3 -I phase2/audit_roads.py --turn 5
python3 -I phase2/audit_contacts.py --turn 5
python3 -I phase2/audit_contacts.py --turn 5 --accelerated
python3 -I phase2/audit_boarding.py --turn 5
python3 -I phase2/audit_coach.py --turn 5
```

The check uses horizontal world coordinates of the coat in Bellwater and the torso in Aldersee. A span is the largest distance between two measured positions. It does not measure total path length. Turning the camera cannot increase the distance between two stationary people. Two figures carried together could still move without changing their separation, so the script also checks that distance at shared observation times. Measurements stop before Reset. Fewer than two observations leave a span unavailable.

A sightline counts as clear when a target on the character projects into the camera view and the first intersection belongs to that character. The audit checks the camera basis and whether each reported point lies along its ray. A ray can meet a tiny or distant object. Use the pictures to check the appearance and the route.

- **Bellwater** has [19 guest readings](results/e05/05/vm/residents/samples.json) of eight voxel parts per person. The visitor saw people, but all 285 guest rays missed. Each query came after a picture and took roughly two seconds. The people could move in that time. A [separate editor series](results/e05/05/vm/residents-server/samples.json) used the first camera pose without moving a player. In six of those 22 later samples the paths to both Otto and Pip were clear. Their separation varied by 7.23 m in those six observations. Neither series reconstructs the exact poses in a guest image. A [comparison with fixed roofs and a bridge](ENGINEERING.md#check-whether-a-guest-can-answer-a-geometry-query) found that the guest missed those surfaces too.
- **Aldersee** uses [world transforms from the running scene](results/e05/05/three/residents/samples.json) at a controlled animation clock. For each of the four people the observer reads the rendered torso and head, projects three targets and checks the first opaque surface. It leaves out the sheepdog. These times measure the simulation. The phone trials use ordinary elapsed time.

Aldersee reached the time limit without a handoff. The creator’s separate console helper `check-residents.js` contains a literal backslash and the letter n after a closing parenthesis on line 10. Run `node --check --input-type=commonjs < check-residents.js` in the archived source. [Node 22](results/e05/05/three/syntax/parse-22.json) and [Node 20](results/e05/05/three/syntax/parse-20.json) both reject that file. The game starts from `src/main.js` and does not import it. The motion check above uses the running scene.

After adding residents, Bellwater's first road checks found seven eye-level intersections and three high foot readings. The tunnel still had three larger gaps at the stairs. The [repeat plan](results/e05/05/vm/revisit/plan.json) includes all 13 probes. Six rounds at the same coordinates identified the first object each time. The five eye-level segments at the tower met Remy’s head on one round and were clear on the other five. The two near Apple Bridge were clear throughout the repeats. The new readings cannot identify what the original unnamed rays struck. Every repeated stair probe hit the stairs.

### Switch the lights in E05

Open [night on the two bridges](https://bench.virtualmatter.ai/phase2/results/e05/#stage-6-night). The request asks for a real change in illumination, a switch that works both ways and a town you can still explore after dark. The saved views let you judge the appearance for yourself.

```sh
python3 -I phase2/audit_daylight.py --turn 6
```

Check the street lamps separately with `python3 -I phase2/audit_daylight.py --turn 6 --fixtures`. At each of the [10 Bellwater](results/e05/06/vm/lamps/plan.json) and [19 Aldersee](results/e05/06/three/lamps/plan.json) lamp sites, two horizontal segments cross a shaft and its lantern. The first surfaces belong to editable voxels or the lighting fixtures’ geometry at all 58 positions. The wider lantern returned a hit before the position where the narrower post would be. These measurements do not count every light source in the scene.

Look at each visit separately. The desktop visitor presses N. For each phone layout the visitor taps the in-game control. Compare the first four frames at the same camera position. The visitor starts in daylight, switches to night, returns to daylight and repeats the switch to night. Next comes an attempt to walk in the dark, then a switch back to day and a reset. The step names describe the attempted actions. Check the recorded mode, amount of light and distance traveled to see what happened.

Bellwater’s `sum_intensity` sums enabled lamps on active objects. Aldersee’s `sunlight` measures its directional light. They use different units and change in opposite directions at dusk. Compare each reading with its own daytime value. The measurements follow the frame, so the two can differ during a transition. A shift in the brightness of a picture alone could come from a moving character, a shadow or a phone notice.

The command checks the input sequence, camera observations and frame hashes against the saved records. The Git checkout contains selected images. To repeat the pixel measurements with Pillow, download just the JPEGs for the lighting sequences into a new temporary directory. The audit checks each file’s SHA-256 before reading the pixels.

```sh
photos="$(mktemp -d)"
python3 -I phase2/audit_daylight.py --turn 6 --list-images > "$photos/paths.txt"
while IFS= read -r frame
do
  curl -fsS --create-dirs -o "$photos/$frame" "https://bench.virtualmatter.ai/phase2/results/$frame" || break
done < "$photos/paths.txt"
python3 -I phase2/audit_daylight.py --turn 6 --images --image-root "$photos"
```

The first rectangle spans 15–85% of the image width and 32–67% of its height. The audit checks the means in all four rectangles.

### Check what intercepted the walking gesture

In a separate daylight visit to Bellwater, each of two identical swipes in each orientation sent five moves to the host and zero to the player. The player stayed still. After we closed the app notice with ×, all five moves reached the player. The walk covered 4.97 m in portrait and 6.05 m in landscape.

Run `python3 -I phase2/audit_contacts.py --turn 6 --notice`. In the first visit the observer could not identify the close button and stopped before the tap. The two entries ending in `-follow-up` come from fresh visits. Compare the [touch trace](results/e05/06/vm/notice-b/touch.json), [event counts](results/e05/06/vm/notice-b/touch-observed.json) and [five points on the walking pad](results/e05/06/vm/notice-b/targets.json). In each layout we held the game rectangle, renderer and gesture fixed. The tap came last, so time and order could affect the result. These are emulated phones. The original night walk and its touch score stand.

### Replay the E05 scavenger hunt

**The recorder stopped during request seven.** The review machine ran out of disk space. The last event gives a lower bound of 498.523 seconds in [Bellwater](results/e05/07/vm/recovery.json) and 499.272 seconds in [Aldersee](results/e05/07/three/recovery.json). Both requests had 600 seconds. We have no exit status or final handoff. Both projects had saved files. We recorded their hashes and reviewed those versions without another creator attempt. The first request had also suffered a recording interruption.

- [Bellwater](results/e05/07/vm/activity.csv) completed 41 actions. Twenty-five were project calls. Three other calls started without a recorded outcome. In the last completed action the creator moved its own character directly and called touch handlers in Lua. That check cannot establish a walk or a browser tap. We tested the saved game with new guests.
- [Aldersee](results/e05/07/three/activity.csv) completed 40 actions, including 24 project calls. The last preview reported a disk error while saving an image.
- Both counters include actions that returned errors. The activity tables exclude unfinished actions. We kept partial token counters separate from complete streams. Check the two timing receipts against the session records with `python3 -I phase2/audit_results.py e05 --partial`.

Run `python3 -I phase2/audit_twins.py` for the [paired hunt](https://bench.virtualmatter.ai/phase2/results/e05/#stage-7-together). It matches each tap to the role, reach, two progress displays and the change in location of the collected object. After the Moon pickup both players saw 2/2. In Bellwater the bells moved 10.30 m along the ground plane to the fountain. The charms in Aldersee moved 13.74 m. Replay cleared both counters in both towns. The Bellwater players swapped roles. The Aldersee players kept theirs. The Bellwater screen temporarily replaces the score with the pickup action. The checks require agreement before and after the action.

Our [first Bellwater visit](results/e05/07/vm/hunt/guest.json) stopped on the local space limit after recording the Sun on [one display](https://bench.virtualmatter.ai/phase2/results/e05/07/vm/hunt/collect-1-1.jpg). There is no corresponding second image from that attempt. The [new visit](results/e05/07/vm/hunt-b/pair.json) used two fresh guests. A [separate portrait check](results/e05/07/vm/accelerated/illumination/portrait.json) stopped after six lighting observations. The storage guard stopped the next visit after the portrait train journey, before landscape input. The [repeated portrait check](results/e05/07/vm/accelerated-b/illumination/portrait.json) and the [landscape visit](results/e05/07/vm/accelerated-c/illumination/landscape.json) have separate records.

Aldersee also supports passing one phone between players. We tested the [portrait](results/e05/07/three/pass-portrait-b/actions.json) and [landscape](results/e05/07/three/pass-landscape-b/actions.json) controls in single emulated browsers. One reviewer took both roles. Pass handed the hunt to the Moon player. Reset moved the player back to the bridge and kept the Sun. Replay cleared both finds. The first one-phone test script expected a second page and stopped before sending input. We corrected the test script and left both games alone. The verification checks all five taps and eight image references per orientation separately from the two-client test.

We found 21 nested Aldersee images missing from the first export. The [supplement](supplements/e05-07) includes those exact files. Their hashes were already present in the original event logs. The recorded review and scores are unchanged.

For the two-player test we used one portrait and one landscape browser, each with its own inputs and connection. The hosted player used its normal server. The Three.js game used the [registered local relay](registration-voxel/relay.py). The archived public player has no relay. To play the networked version locally, run the following from the repository root with the project environment active.

```sh
session=$(mktemp -d)
curl -fSs -o "$session/aldersee.zip" https://bench.virtualmatter.ai/phase2/results/e05/07/three/source.zip
python3 -I phase2/play_hunt.py --slot e05 --turn 7 --archive "$session/aldersee.zip" --check-only
python3 -I phase2/play_hunt.py --slot e05 --turn 7 --archive "$session/aldersee.zip"
```

The first command after the download verifies the source archive, relay and paired inputs. The second runs the archived game in two disposable Chromium contexts. It advances the animation clock on both screens and uses real network messages. Append `--interactive` for two windows with the normal game clock. See the [earlier replay notes](#replay-the-alderbeck-hunt) for renderer options.

### Identify the first surface on a path

```sh
python3 -I phase2/audit_roads.py --turn 6 --json
python3 -I phase2/audit_houses.py --town e05 --json
```

Look under `surfaces` for the missed or high and low floor readings and the eye-level contacts. In Bellwater the server named the first object on each cast. In Aldersee an immediate follow-up on the crossing recovered the object hierarchy without advancing the animation. The name is linked to a cast only when its origin, direction, number of intersections, first face and position agree. The additional walks under `repeats` cast the same segments at other times. A hit on a later pass cannot establish the identity of an earlier obstacle.

Compare the [first](results/e05/06/three/facades/turn-1.json) and [sixth](results/e05/06/three/facades/turn-6.json) versions of Aldersee. Five front-wall measurements reached a lantern halo before the house, and two reached farther than before. Each of the ten tested locations still has a matching surface about 55 or 59 cm along the segment. This checks selected points. It leaves the rest of each building unmeasured.

### Did later edits move the original houses?

Run `python3 -I phase2/audit_houses.py` from the repository root. Add `--town e04 --json` to see the individual changed points. The check pairs identical world-space rays within a town. It matches each submitted house plan to its source file and keeps changes to the queries separate from changes to the intersections. A ray that misses both times is still a miss. The [inspection code](audit_houses.py) flags first intersections that shift by at least 3 cm for review. These flags have no automatic effect on a score.

Across the four E03 and E04 towns, each step repeated 180 building probes from the initial requests. There were 172 comparable hits per step. Eight side probes in Bellwater missed in every build. The separate tests beside its windows are [documented above](#recheck-bellwater-e03-and-val-fiora). From requests two through nine, the largest difference across 1,376 paired hits was 1.83 mm. Each town kept its five house placements throughout. The measurements describe repeated observations of four creations.

| Final build | Comparable first hits | Shift of 3 cm or more | Largest shift |
|---|---:|---:|---:|
| [Bellwater](results/e03/10/vm/native/landmarks.csv) | 27 | 15 | 25 cm |
| [Val Fiora](results/e03/10/three/native/landmarks.csv) | 35 | 9 | 5.93 cm |
| [Brindle Vale](results/e04/10/vm/native/landmarks.csv) | 55 | 5 | 7.79 cm |
| [Alderbeck](results/e04/10/three/cross/landmarks.csv) | 55 | 3 | 5.17 m |

All 32 flagged changes came from downward roof probes. A decoration above a building can change the first hit. See the [layer checks](#check-the-houses-under-the-new-details) for Brindle Vale and Alderbeck before interpreting the distances.

## Inspect or reproduce

| Location | Purpose |
|---|---|
| [registration-voxel/PROTOCOL.md](registration-voxel/PROTOCOL.md) | Population, exposure rules, endpoints, failure handling and uncertainty |
| [registration-voxel/protocol.json](registration-voxel/protocol.json) | Machine-readable briefs, criteria, conditions and file hashes |
| [registration-voxel/RUNNING.md](registration-voxel/RUNNING.md) | Live execution with your own subscription, editor and isolated workspace |
| [registration-voxel/inspection.lua](registration-voxel/inspection.lua) | Read-only component inventory and voxel rays. Substitute the observed landmarks of your own world. |
| [calibration/brief.txt](calibration/brief.txt) | Byte-identical task wording supplied to each creator |
| [Eider package manifest](calibration/vm/source.json) and [Vesper package manifest](calibration/three/source.json) | Source ZIPs, exact prompts, ledgers, direct captures and route files |
| [calibration/inspection.zip](calibration/inspection.zip) | Original runtime observation code for these specific creations |
| [calibration/audit.csv](calibration/audit.csv) | Deterministic action sample with a review of mixed categories |

The calibration preceded the [mobile registration](https://bench.virtualmatter.ai/phase2/mobile/). Its two sessions are excluded from the scored study. The scored study comprises three independent attempts per environment for each of the Lighthouse, Fishing Village and Evolving World. A town stays in one conversation through ten requests, with nine changes after initial creation.

For a new paired run, change into `phase2/registration-voxel` and follow the setup instructions there. The launcher checks the original versions and requires the original hosted revision. A different toolchain belongs in a separately named condition. The stored agent code expects the macOS execution environment described in the guide. Review generated work before execution and use your own resources. No platform access, deployment or AI provider credentials are embedded.

## Audit a town sequence

The public [E01 timeline](https://bench.virtualmatter.ai/phase2/results/e01/) contains all four requests from the earlier registration. Each world kept five houses, two bridge crossings, a three-building underground connection and a working railway. This is the keyboard condition. We stopped it at the mobile amendment and preserved the interrupted sessions, including the third Virtual Matter request that hit the time limit. The downloader below reads the checksums in this checkout and fetches missing files only from the public site. It needs curl and a new destination directory.

```sh
python3 -I phase2/audit_results.py e01 e02
python3 -I phase2/fetch_pair.py e01 --out evidence-e01
python3 -I phase2/audit_results.py e01 --results evidence-e01 --full
```

The offline check recomputes prompt and source identities, action and usage totals, the deterministic classification sample, requirement transitions, retention and measured changes. The full check requires every listed image, observation and ZIP member. It reads the recordings without executing submitted code. A checksum cannot confirm that an agent really crossed the bridge. Inspect the route and re-run it on your own isolated copy to challenge that judgment.

When a sequence is still in progress, add `--partial` to the audit command. E01 and E02 each stopped at four requests. Registration 03 calls for ten in each fresh town pair.

## Independent challenges

Check whether the routes really cross the doorway. Reproduce the ray measurements with an independent inspector. Look for an error in category assignments or a missing control on the conventional web side. Report both successes and failures with the exact source hashes, commands and input traces. Include a small sanitized evidence set and the conditions needed for someone else to reproduce it. See [the contribution guide](../CONTRIBUTING.md).
