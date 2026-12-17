Created **Val Fiora**, an alpine village with five furnished, enterable homes, connected roads, a working waterwheel, fountain, mountain scenery and farm animals.

**Play** — Open `dist/index.html` through the project preview.

| Action | Desktop | Phone |
|---|---|---|
| Walk | WASD | Left joystick |
| Look | Mouse drag | Drag the scene |
| Overview | O | Overview button |
| Reset | R | Reset button |

Cross the bridge to find the mill on your left and bakery on your right. Follow the fountain square loop to the weaver, clockmaker and florist. Press **O** for my preferred elevated village view.

The editable Three.js construction starts in `src/world.js`. Rebuild with `sh build.sh` and run geometry and navigation tests with `sh test.sh`. [GUIDE.md](GUIDE.md) contains landmark coordinates, inspection instructions and construction details.

**Verified** in Chromium at desktop, portrait and landscape sizes, including simultaneous touch walking and turning, overview, reset and scroll prevention. All five entrance tests passed. No console errors were reported.

Physical phones remain unverified. Preview frame rates varied, upper floors are decorative, and collision uses simplified footprints. The scenery uses native geometry, with shader-based lighting, atmospheric effects and an HTML/SVG interface.