# What changed in the live comparison

MatterBench compares how often the same coding agent delivers every requested feature in a hosted Virtual Matter world and a Three.js scene. Atomontage develops Virtual Matter and sponsors the study.

**16 of 18 worlds have reached their final request.** Reviewers have checked [66 of 72 scheduled requests](https://bench.virtualmatter.ai/phase2/benchmarks/scene/#progress). Each Lighthouse or Fishing Village takes one request per world. An Evolving World takes ten requests in one continuing conversation. [Play the worlds and filter the measurements](https://bench.virtualmatter.ai/phase2/benchmarks/scene/).

## Results for each creative brief

The fractions show verified functional requirements out of all applicable requirements at the stated request. A partial touch result counts against full completion. Visual preferences need separate votes. Each row describes two independently built worlds.

| Trial IDs and playable worlds | Creator setup | Request | Virtual Matter | Three.js |
|---|---|---:|---|---|
| [E03 · Evolving World](https://bench.virtualmatter.ai/phase2/results/e03/#stage-10) | Original | 10/10 | [Bellwater · E03](results/e03/10/vm/result.json) 14/15 · review touch | [Val Fiora](results/e03/10/three/result.json) 15/15 |
| [L01 · Lighthouse](https://bench.virtualmatter.ai/phase2/results/l01/#stage-1) | Original | 1/1 | [Gannet Rock](results/l01/01/vm/result.json) 10/11 · review touch | [Kestrel Head](results/l01/01/three/result.json) 11/11 |
| [V01 · Fishing Village](https://bench.virtualmatter.ai/phase2/results/v01/#stage-1) | Original | 1/1 | [Brinewick Bay](results/v01/01/vm/result.json) 9/10 · review touch | [Brinebell](results/v01/01/three/result.json) 10/10 |
| [E04 · Evolving World](https://bench.virtualmatter.ai/phase2/results/e04/#stage-10) | Original | 10/10 | [Brindle Vale](results/e04/10/vm/result.json) 15/15 | [Alderbeck](results/e04/10/three/result.json) 15/15 |
| [L02 · Lighthouse](https://bench.virtualmatter.ai/phase2/results/l02/#stage-1) | Capture control | 1/1 | [Saltwick Sound](results/l02/01/vm/result.json) 10/11 · review touch | [Gannet Rock](results/l02/01/three/result.json) 11/11 |
| [V03 · Fishing Village](https://bench.virtualmatter.ai/phase2/results/v03/#stage-1) | Capture control | 1/1 | [Skerry](results/v03/01/vm/result.json) 9/10 · review touch | [Brinewick](results/v03/01/three/result.json) 10/10 |
| [V02 · Fishing Village](https://bench.virtualmatter.ai/phase2/results/v02/#stage-1) | Indexed | 1/1 | [Gullhaven](results/v02/01/vm/result.json) 9/10 · review touch | [Gullhaven](results/v02/01/three/result.json) 10/10 |
| [L03 · Lighthouse](https://bench.virtualmatter.ai/phase2/results/l03/#stage-1) | Indexed | 1/1 | [Eider Light](results/l03/01/vm/result.json) 11/11 | [Kestrel Head](results/l03/01/three/result.json) 11/11 |
| [E05 · Evolving World](https://bench.virtualmatter.ai/phase2/results/e05/#stage-7) | Indexed | 7/10 | [Bellwater](results/e05/07/vm/result.json) 11/12 · review touch | [Aldersee](results/e05/07/three/result.json) 12/12 |

### What the indexed town creators delivered first

The local disk filled before the first handoff. Both saved projects survived. [Open Guest](https://bench.virtualmatter.ai/phase2/results/e05/#stage-1-guest) to compare the bridge views. The two creators reached 3/4 and 4/4. The [first portrait gesture](https://bench.virtualmatter.ai/phase2/results/e05/#stage-1-portrait) reached the host instead of Bellwater’s walking pad. [With acceleration](https://bench.virtualmatter.ai/phase2/results/e05/#stage-1-accelerated), both games received the gesture. We kept the partial score. [Read the recovery notes](README.md#check-the-first-indexed-town) and [see the guide lookups](https://bench.virtualmatter.ai/phase2/benchmarks/scene/#guide-use).

### Bridges, tunnels and the phone replay

Both towns retained their [river crossings](https://bench.virtualmatter.ai/phase2/results/e05/#stage-2-bridges). In the [tunnel comparison](https://bench.virtualmatter.ai/phase2/results/e05/#stage-3-tunnels), a separate actor in Bellwater and a keyboard player in Aldersee travelled underground between three buildings. Overhead probes returned surfaces at 44/48 and 46/48 points. A keyboard guest in Bellwater reached [a grey view](https://bench.virtualmatter.ai/phase2/results/e05/#stage-3-landing) about 10 cm from wall trim, then [backed up and turned](https://bench.virtualmatter.ai/phase2/results/e05/#stage-3-turn).

The local recorder stopped during the first landscape check. The new landscape visit moved 5.56 m. The [host covered the walking pad after reset](https://bench.virtualmatter.ai/phase2/results/e05/#stage-3-reset) in both orientations. [Recheck the traces](README.md#recheck-the-e05-underground-walk) and [see the phone interface findings](ENGINEERING.md#1-keep-app-offers-clear-of-movement-controls).

### A ride in each town

Both [trains](https://bench.virtualmatter.ai/phase2/results/e05/#stage-4-train) carried a player farther than the requested eight metres. On the keyboard runs the passenger travelled 30.87 m with Bellwater’s coach between two readings and 20 m with Aldersee’s railcar to Pine Point. [Boarding](https://bench.virtualmatter.ai/phase2/results/e05/#stage-4-board) and changing cabs move the player even when the train stands still. [Recheck the rides](README.md#recheck-the-e05-train-rides) for the displacement calculation and the separate phone tests.

### Following residents through town

Both towns added [moving residents](https://bench.virtualmatter.ai/phase2/results/e05/#stage-5-people). Open **Later** to see how far the bakers and post carriers travelled from the first view. On clear sightlines, the distance between two residents changed by 7.23 m in Bellwater and 8.32 m in Aldersee. The [checks](README.md#follow-the-e05-residents) used different clocks and viewpoints. These distances establish movement. They do not rank the towns.

Aldersee reached the ten-minute limit. Its optional check script had a syntax error. Its game still ran. In Bellwater the app offer again blocked walking after Reset on both software-rendered phone layouts. Both accelerated visits reached the station and finished the train ride.

### What changed after dark

At the same camera position the player switched from [day](https://bench.virtualmatter.ai/phase2/results/e05/#stage-6-day) to [night](https://bench.virtualmatter.ai/phase2/results/e05/#stage-6-night) and back. Bellwater enabled 83 lamps and lowered the sun. Aldersee reduced the directional light from 2.50 to 0.638 and the sky fill from 1.57 to 0.602. Compare each town with its own daytime view. The units differ. Recheck the recorded controls, positions and readings with `python3 -I phase2/audit_daylight.py --turn 6`.

Aldersee’s first phone walks after dark covered 6.32 m in portrait and 5.08 m in landscape. Bellwater’s first portrait walk covered zero metres with the app offer over the walking pad. A timeout left the game’s event count unknown. A local disk limit interrupted the landscape review after four lighting readings. Both creator submissions had already been saved. The separate landscape visit leaves the incomplete observation in place.

A separate daylight check in Bellwater used the same swipe twice per layout. With the [app notice over the walking pad](https://bench.virtualmatter.ai/phase2/results/e05/06/vm/notice-b/portrait-attempt-2.jpg), the host registered all five moves on each swipe and the player registered none. After we [closed the notice](https://bench.virtualmatter.ai/phase2/results/e05/06/vm/notice-b/portrait-close-offer.jpg), the player registered all five and walked 4.97 m in portrait and 6.05 m in landscape. The renderer and game rectangle stayed fixed within each layout. The tap came last. Recheck with `python3 -I phase2/audit_contacts.py --turn 6 --notice`.

### What the other player could see

In [the scavenger hunt](https://bench.virtualmatter.ai/phase2/results/e05/#stage-7-together), one player found the Sun by the bakery. The other player was still on the bridge when the counter changed to 1/2. Compare the [weaver clue in Bellwater](https://bench.virtualmatter.ai/phase2/results/e05/07/vm/hunt-b/collect-1-2.jpg) with the [inn clue in Aldersee](https://bench.virtualmatter.ai/phase2/results/e05/07/three/hunt/player-2/collect-1.jpg). After the Moon pickup both screens showed 2/2. Replay cleared both counters. Only Bellwater swapped roles.

Both creator recordings ended early when the review machine ran out of space. The last events came at 498.523 and 499.272 seconds of the 600-second allowance. The saved files support a functional check. We cannot calculate either completion time. The first Bellwater review stopped after [only the first screen recorded a point](https://bench.virtualmatter.ai/phase2/results/e05/07/vm/hunt/collect-1-1.jpg). We kept it alongside the separate two-guest visit. See the [replay and timing notes](README.md#replay-the-e05-scavenger-hunt).

### Interrupted lighting request

In [E04 request six](https://bench.virtualmatter.ai/phase2/results/e04/#stage-6-night) the workspace credit limit ended both turns early. Brindle Vale used 347 of 600 seconds and Alderbeck used 369. The saved builds are the original submissions. Each switched between day and night on desktop and in portrait and landscape phone emulation. In [Alderbeck](results/e04/06/three/result.json), both bridges still carried the player. A [shader error](results/e04/06/three/water/diagnostic.json) left only the ripples visible in the channel. The combined river and bridges requirement moved from verified to partial.

### Two players and the return of the river

In [request seven](https://bench.virtualmatter.ai/phase2/results/e04/#stage-7-together) two players in each town took separate items. Both screens went from 0/2 through 1/2 to 2/2. The [Brindle Vale guests](results/e04/07/vm/hunt-b/pair.json) switched roles on replay. The [Alderbeck players](results/e04/07/three/hunt-c/pair.json) voted for the next round. The public Three.js player has no shared server. [Replay both players locally](README.md#replay-the-alderbeck-hunt) using the saved code and relay. Alderbeck’s [river surface and ripples](results/e04/07/three/water/gl.json) rendered together again. Both bridges carried the player. The Brindle Vale creator timed out at ten minutes. The reviewer repeated an interrupted project download and two-player check on the saved build.

### A new district and the original houses

Both creators hit the time limit in [request eight](https://bench.virtualmatter.ai/phase2/results/e04/#stage-8-district). Each saved build kept all 12 previous checks and added a connected district. The five original houses matched all 55 roof and wall samples in each town. A guest walked 86.41 m through Windmill Fair. The 87.76 m keyboard route through Copper Row clipped a [sign](https://bench.virtualmatter.ai/phase2/results/e04/#stage-8-signs). Another route passed it cleanly. The [inspection notes](ENGINEERING.md#separate-missing-data-from-empty-geometry) explain why empty guest flags in Brindle Vale were inconclusive.

### Watching a second player

In [request nine](https://bench.virtualmatter.ai/phase2/results/e04/#stage-9-partner) each player walked while the other stood still, then the two switched roles. At four stops in each town the other client displayed the moving character within a millimetre of the player’s reported position. The measurements describe those stops and cannot establish network latency. Both players contributed to a shared 2/2 score. In Brindle Vale the recorder ran out of local disk space after the original pickups and both scores were recorded, then again at the start of a separate check. Play again remains unverified. Reset worked in both phone layouts.

### The final town views

Compare the [bridge lights at night](https://bench.virtualmatter.ai/phase2/results/e04/#stage-10-night) and the [clocks from the paths](https://bench.virtualmatter.ai/phase2/results/e04/#stage-10-clocks). Brindle Vale reached the ten-minute limit. Alderbeck took 588 seconds. Both saved towns passed 15 of 15 functional checks. Two players finished the hunt and started another round in each town. The [roof measurements](README.md#check-the-houses-under-the-new-details) distinguish the original houses from the new ridge tiles and chimney smoke. An [independent comparison](https://bench.virtualmatter.ai/phase2/review/e04/) is still needed to judge whether either town looks better.

### What earlier work tells us

The [28 requests saved before the amendment](https://github.com/AtomontageInc/matterbench/tree/7b5602b/phase2/results) include an entire ten-request town in both environments, two short briefs in both environments and the first two requests of a second town. They establish the original setup, including where the player interfered with phone input. E04 keeps its original tools and conversations. Its later requests measure changes to the same towns.

On the three completed original comparisons before the amendment, Three.js delivered every functional requirement in 3/3 worlds. Virtual Matter did so in 0/3. All three of those Virtual Matter worlds had one partial result for touch. The [last Bellwater and Val Fiora update](https://bench.virtualmatter.ai/phase2/results/e03/#stage-10) retained all 14 and 15 previously verified requirements respectively. A working feature can survive a long sequence of edits even when another check stays partial.

In a full clone of the research branch, this command checks the 28 records, earlier registration files, calibration and the E01 and E02 archives against the last commit before the amendment. No output and exit status 0 mean the tracked versions match.

```sh
git diff --exit-code 7b5602b4aaae0919cf4263925505c203b581fef4 HEAD -- \
  phase2/registration phase2/registration-mobile phase2/registration-voxel phase2/calibration \
  phase2/results/e01 phase2/results/e02 phase2/results/e03 phase2/results/l01 phase2/results/v01 \
  phase2/results/e04/01 phase2/results/e04/02
```

## Does a documentation index help?

The [amendment](indexed/DESIGN.md) changes the image capture timing for both new Virtual Matter variants. Both keep the same budget. The indexed version also asks the creator to open an index and voxel guide. Within each brief compare those two Virtual Matter worlds. Three.js remains the environment comparison. The index is unavailable to that creator.

| Brief | Indexed checks | Control checks | First to start | Seconds between starts | First input evidence in seconds, indexed / control |
|---|---:|---:|---|---:|---:|
| Lighthouse | L03 11/11 | L02 10/11 | L02 | 2,683.5 | 1,127.7 / 416.5 |
| Fishing Village | V02 9/10 | V03 9/10 | V02 | 8,289.9 | 761.9 / 505.5 |

Both indexed creators opened the index and voxel guide. Both fishing villages met 9/10 checks. In V03 the creator reached the time limit. Its saved world worked for new visitors. The browser offer covered Reset in portrait. The [building count correction](README.md#recheck-skerry-and-brinewick) leaves the Three.js score unchanged. The lighthouse using the guide met all 11 checks. The host displayed an app suggestion over the walking pad in the control. This difference could arise from the player, renderer or timing. Time to input is the upper bound from the first recorded response to a creator action. It includes the creator’s choice of when to try the controls. It does not measure frame latency.

The order reverses across the two briefs. There is only one build per condition on each brief. These results cannot tell us whether the guide caused a change. E05 is assigned to measure repeated use without a corresponding ten-request control under the new capture rules.

## Decisions for the next tests

1. Prioritize a recovery test for interrupted saves and keep host messages clear of phone controls. The [engineering notes](ENGINEERING.md) link the saved requests, observations and potential fixes.
2. Repeat touch checks on physical phones. These trials record browser emulation in both orientations. Capture software and accelerated rendering separately, keeping first attempts and failures.
3. Collect independent blinded votes before publishing preference rankings. Keep the [small object trials](objects/PROTOCOL.md) separate. They use a different model and a fixed viewer. The [configuration report](FAMILIES.md) distinguishes measured settings from missing combinations.

Run these checks at the repository root with Python 3.12. The reports keep setups separate and show the trial identifiers, request counts and timing records.

```sh
python3 -I phase2/audit_results.py --partial
python3 -I phase2/compare.py --partial
python3 -I phase2/families.py --documentation
python3 -I phase2/families.py --coverage
```
