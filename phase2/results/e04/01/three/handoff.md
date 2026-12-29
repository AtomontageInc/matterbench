Built **Alderbeck**, a walkable alpine village with five furnished homes, connected roads, a working watermill, fountain, orchard and sheep pasture.

**[Runnable site](dist/index.html)** · [Guide and landmark coordinates](GUIDE.md) · [Editable Three.js entry point](main.js)

### Controls

| Action | Desktop | Phone |
|---|---|---|
| Walk | WASD | Left thumbstick |
| Look | Mouse drag | Drag with your right thumb |
| Reset | R | Reset |
| Elevated overview | O | Overview / Return |

Doors open automatically as you approach.

### Explore

Cross the bridge toward the fountain at `(0, −2)`. The mill is on your left, the inn on your right. Beyond the square are the bakery, Clock House and Honey Cottage. Follow the outer lane to reach the orchard and pasture.

**Press O for my preferred showcase view**, looking from `(6, 34, 32)` across the village.

### Build and verification

Run `sh build.sh` to rebuild `dist/` or `node check.js` to verify geometry and entrance accessibility. Inspect `town.player` and `town.openDoors` in developer tools.

I tested desktop controls and simultaneous two-finger walking and turning in both requested mobile browser orientations. Reset, overview and door entry worked. All five entrances passed geometry checks, and the final preview reported no console errors.

The scenery is procedural Three.js geometry. Non-geometric effects include sky shading, fog, lighting, ambient occlusion and interface elements.

**Limitations:** Upper floors are decorative. Software-rendered previews had low frame rates, and physical-phone performance remains unverified.