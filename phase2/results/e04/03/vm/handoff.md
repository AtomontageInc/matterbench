Added **Dyers’ Walk**, an underground tunnel system connecting Clock House, the Loom and Herb Cottage. All five houses, both bridges and the original camera poses remain in place.

### Explore
Cross Alder Bridge toward the clock tower. Enter through a diamond-marked doorway and follow the rug downstairs.

| Underground landmark | World coordinates | Route |
|---|---|---|
| Clock junction | (0, 75.34, −22.65) | Gold |
| Loom cellar | (−15.05, 75.34, −14.49) | Blue |
| Herb cellar | (15.05, 75.34, −14.49) | Green |

### Controls
- **Desktop:** WASD to walk, mouse drag or arrow keys to look, R to reset, O for the preferred overview.
- **Phone:** Walk stick and simultaneous look drag, plus Reset and Overview/Return buttons.

### Saved build
Load **InitScene**. The editable construction source is `Vale/Brindle Vale.lua`, with `self:construct()` and `vaults()` as entry points. `GUIDE.md` contains rebuilding and inspection instructions.

All physical additions use native Vox geometry. Lighting, sky, interface and fountain spray use standard engine effects.

### Verification
All 1,377 underground geometry checks passed, alongside both bridge checks and movement regressions at five screen sizes. A fresh portrait guest registered simultaneous walking and turning, overview and reset.

The browser intermittently failed to capture guest frames, so I verified touch actions through live player state. Landscape passed simulated control tests but remains unverified in a fresh landscape guest.