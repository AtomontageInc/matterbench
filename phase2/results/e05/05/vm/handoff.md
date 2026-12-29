Added **five animated residents** to Bellwater, each with a distinct outfit, occupation and daily route.

| Resident | Where to find them |
|---|---|
| Pip, the post carrier | Station, Mill Bridge and fountain |
| Otto, the baker | Bread stall and south bank |
| Iris, the weaver | Weaver’s house and herbalist |
| Alba, the fruit seller | Orchard and Apple Bridge |
| Remy, the clockmaker | Clock tower and village square |

They walk, turn, pause and wave. Their bodies, clothing and carried goods are editable native voxel geometry.

**Controls remain unchanged.** WASD and mouse drag on desktop, walking stick and simultaneous drag-to-look on mobile. E or the labelled touch button operates the train. R resets and O opens the preserved overview.

**Best viewing spot:** Start on Mill Bridge at `(0.32, 3.78, 19.5)` and watch the deliveries approaching from town.

The finished scene is saved in `Scenes/InitScene`. `Vale.lua` constructs the residents through the `Neighbours` layer, and `Rounds.lua` animates them. `GUIDE.md` includes coordinates, reconstruction steps and live inspection commands.

I tested movement in portrait and landscape guests, verified the landscape train ride, and reran the bridge, doorway and tunnel checks. Final diagnostics were clear.

Residents can overlap the player at close range. The portrait train retest was interrupted by a browser loading issue. Lighting, atmosphere and interface controls remain the only non-voxel visual elements.