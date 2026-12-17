Added **Lantern Hall**, a walkable underground tunnel network connecting the Weaver’s House, Clock House and Florist. All five houses, both bridges and the original camera poses remain in place.

### Explore
Cross Mill Bridge and follow the road beyond the fountain. Look for green **TUNNELS** signs above three doors. Inside, walk around the right-hand railing and descend the stairs. Colour-coded paths and illuminated destination signs guide you underground.

### Controls
- **Desktop:** WASD to walk, mouse drag to look, R to reset, O for overview.
- **Phone:** Walk stick and simultaneous look drag, plus Overview, Return and Reset buttons.

Press **O** for the recommended village overview.

### Build and verification
- Runnable entry is `dist/index.html`. Rebuild with `sh build.sh`.
- Editable construction starts in `src/world.js`, `src/passages.js` and `src/vaults.js`.
- Lantern Hall is at **(1, −4.08, −2)** in world space. `GUIDE.md` lists all stair coordinates, inspection commands and lighting effects.

All six building-to-building routes passed automated walking tests, alongside the original doors and bridges. Desktop and both touch orientations were checked in Chromium, including simultaneous walking and turning. No console errors were reported.

Physical phones remain unverified. Touch emulation occasionally produced longer-than-expected movement during sustained swipes.