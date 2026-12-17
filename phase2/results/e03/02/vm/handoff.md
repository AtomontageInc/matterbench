**Bellwater’s river expansion is complete and saved.** All five original houses, the Landing Bridge, and both camera poses are preserved.

- **Rowan Bridge** at `(-6, 1.62, 13.5)` is a covered timber crossing toward the bakery. Look upstream for the waterfall.
- **Heron Bridge** at `(16.65, 2.24, 13.5)` is a rising stone crossing toward the sheep pasture.

From arrival, step back about a metre and follow the riverside path left or right.

**Controls:** WASD and left-mouse drag on desktop. Use the Walk stick and simultaneously drag to look on touch. **O / Overview** opens the elevated view, **O / Return** resumes walking, and **R / Reset** restores arrival.

**Testing:** Both bridges passed traversal tests in both directions. Portrait and landscape browser guests successfully handled walking, turning, overview and reset. All 836 route-clearance checks, 474 deck probes and 225 original-route checks passed.

Open `Scenes/InitScene` to play. [GUIDE.md](GUIDE.md) documents reconstruction, coordinates and live inspection. The editable construction entry point is `Bellwater.lua`, with river geometry in `Bellwater/River.txt`. Physical scenery uses native voxels. Water, lighting, sky and UI use engine effects.

The hosted browser occasionally displayed a performance notice. Physical phone hardware and a full server restart remain unverified.