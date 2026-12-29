Added **Lantern Way**, a walkable underground tunnel system connecting Willow Mill, Clock House and the Stag Inn. All five buildings, both bridges and the original camera poses remain in place.

### Finding the tunnels

Enter any door marked **TUNNEL ↓** and walk down the stairs. Follow the illuminated signs and color-coded arrows.

| Entrance | Stair coordinates (X, Y, Z) |
|---|---|
| Willow Mill | −9, 0.09, 4.35 |
| Clock House | −1.6, 0.09, −13 |
| Stag Inn | 9.7, 0.09, 3.3 |

The galleries run at Y −3.71. I rearranged furniture in these three rooms to accommodate the staircases.

**Controls:** WASD and mouse drag, or the touch stick and simultaneous look drag. **R / Reset** restores arrival. **O / Overview** opens the original elevated showcase view.

### Build and verification

[Runnable site](dist/index.html) · [Guide](GUIDE.md) · [Construction entry point](main.js) · [Tunnel geometry](tunnels.js)

Run `sh build.sh` to rebuild and `node check.js` to verify geometry. Inspect `town.player`, `town.stairs` and `town.directions` in developer tools.

All three underground routes passed automated traversal checks, including 560 floor and headroom samples. Both bridges and all five entrances also passed. I tested portrait and landscape touch controls, desktop movement, stair traversal and overview/reset in Chromium.

The tunnels, stairs, lamps and signs are genuine Three.js geometry. Lighting and directional guidance use shaders and HTML. Physical-phone performance remains unverified.