Alderbeck now has a winding river and **two fully walkable bridges**. All five original houses, their interiors, controls and camera poses remain in place.

- **Stone Bridge** at `(0, 13)` has a new masonry arch.
- **Orchard Bridge** at `(−16.7, 13)` is a covered timber crossing with lanterns and flower boxes.
- A riverside path connects both crossings, passing a moored skiff and the working watermill.

### Play

| Action | Desktop | Phone |
|---|---|---|
| Walk | WASD | Left thumbstick |
| Look | Mouse drag | Simultaneous right-thumb drag |
| Reset | R | Reset |
| Overview | O | Overview / Return |

Use **O in desktop or landscape** for the best view of both bridges.

### Build and verification

[Runnable site](dist/index.html) · [Guide](GUIDE.md) · [Construction entry point](main.js)

Run `sh build.sh` to rebuild and `node check.js` to verify geometry. Inspect `town.player` and `town.bridge` in developer tools.

I tested both crossings, portrait and landscape touch controls, desktop movement, automatic doors and overview/reset. All five entrances and 393 samples along each bridge passed geometry checks. The final browser diagnostics were clear.

The water uses indexed Three.js geometry with animated shader ripples and glints. Physical-phone performance remains unverified, and the preserved portrait overview crops part of the western bridge.