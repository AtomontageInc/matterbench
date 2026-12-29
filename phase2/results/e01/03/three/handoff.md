Added **the Lantern Ways**, a walkable underground tunnel network connecting three original buildings through a shared hall, 3.84 metres below ground.

[Open the village](dist/index.html) · [Updated guide](GUIDE.md)

| Entrance | Route marker |
|---|---|
| Pip & Pail | Red apple |
| Wren Mill | Green windmill |
| Honey Hill | Blue bee |

**Start at Wren Mill** for the shortest descent. Enter the open doorway beside the sails and follow the green runner downstairs. Colored borders, lanterns and directional signs guide you between buildings.

**Controls:** WASD to walk, mouse drag or arrows to look, Shift to hurry, E for notes, M for sound, R to reset, O for overview and H to hide the interface.

Press **O** to locate all three entrances, then **H** for an unobstructed overview. The original camera poses are preserved.

**Verified in Chromium:** All six directional tunnel journeys using the walking and collision code, both bridges in both directions, all five household notes, overview and reset. Final diagnostics were clear.

Rebuild with `sh build.sh`. Editable source remains in `src/`. Software WebGL performance varies, and small decorative objects can overlap the player. Audio playback remains unverified by ear.