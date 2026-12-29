Built **Brinebell**, a playable Three.js fishing village with five buildings, four furnished interiors, three fishing boats, a sheltered harbor and a connected waterfront.

### Play
- **Desktop:** WASD to walk, mouse drag or arrow keys to look, **R** to reset, **O** for the showcase overview.
- **Phone:** Use the Walk stick and drag with a second finger to look. Tap Overview, Walk or Reset.

Walk straight from the pier to the inn. The Fish Market is left, the Boat Works is right, and the Sail Loft is behind the market.

### Files
- [Runnable site](dist/index.html)
- [Guide, landmark coordinates and rebuild instructions](GUIDE.md)
- [Editable world construction](village.js) — `build()`

Rebuild with `sh build.sh`. Inspect live state through `window.port.player`.

**Verified** in fresh Chromium previews at desktop, portrait and landscape sizes, including simultaneous touch walking and turning, reset, overview and interior access. No final browser errors were reported.

**Limitations:** The lighthouse is exterior-only. Water, atmospheric lighting and foam use shader effects. Software rendering in the preview was sometimes slow, and physical phone hardware remains untested.