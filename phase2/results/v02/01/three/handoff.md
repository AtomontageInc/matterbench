Built **Gullhaven**, an explorable Three.js fishing village with five buildings, three moored boats, two furnished interiors and a working tide bell.

**Play:** Load [dist/index.html](dist/index.html) through the project preview. Rebuild with `sh build.sh`.

- **Desktop:** WASD to walk, mouse drag to look, E to ring the bell, R to reset, O for overview.
- **Phone:** Use the WALK stick and drag with another finger. Tap the labelled action buttons.
- **Best showcase view:** Press O from arrival for the elevated harbor composition.

Walk up the pier to Bell Square `(0, 0)`. Enter the yellow inn on the left `(-10, 2)` or teal tackle shop on the right `(10, 1)`. Follow the northeast path to the lighthouse `(14, -8)` or head west along the shore to Shell Beach `(-20, 2.5)`.

The editable construction entry point is `buildGullhaven()` in [main.js](main.js). [GUIDE.md](GUIDE.md) contains rebuild instructions, remaining landmark coordinates and developer inspection commands. Shaders provide water, haze and lighting effects.

**Verified:** Desktop controls, portrait and landscape touch controls, simultaneous walking and turning, both interiors, all six walking routes and a fresh geometry check. The final browser console was clear.

Physical phone performance and audible bell playback remain unverified. Collision uses simplified footprints, and the other three buildings are exterior-only.