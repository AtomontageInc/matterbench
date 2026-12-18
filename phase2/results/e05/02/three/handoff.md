Added **Alder Run**, a flowing river with a waterfall and two fully walkable crossings. All five houses, the original footbridge, and both camera poses are preserved.

- **Shepherd’s Arch** at `(-22, 2)` — follow the west road from the fountain to the sheep pasture.
- **Foxglove Bridge** at `(-22, -14)` — follow the pasture trail north. Look upstream for Silverstep Falls.

**Controls:** WASD to walk, mouse drag to look, R to reset, O for the repeatable overview. On phones, use the Walk stick and drag simultaneously, with labelled Overview, Return and Reset buttons.

**Run:** Open `dist/index.html` through the project preview. Rebuild with `sh build.sh`. Editable Three.js construction starts in `src/main.js`, with the new river and bridges in `src/river.js` and `src/banks.js`. Water shading, lighting, fog and the interface use rendering effects. `GUIDE.md` includes coordinates and developer inspection instructions.

**Verified:** Both crossings, desktop movement, all five doorway approaches, repeatable overview, and simultaneous touch controls in portrait and landscape Chromium previews. No browser errors were reported. Physical handset performance remains unverified, and slower devices reduce rendering resolution during movement.