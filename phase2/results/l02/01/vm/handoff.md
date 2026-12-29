Built and saved **Saltwick Sound** in Virtual Matter’s `Scenes/InitScene`. The island includes a working 31°/second amber beacon, 96 physical spiral steps, a continuous balcony, a caretaker’s cottage, a moored skiff and a rocky coastline.

### Explore
| Action | Desktop | Phone |
|---|---|---|
| Walk | WASD | Walk stick |
| Look | Mouse drag or arrow keys | Drag with another finger |
| Reset | R | Reset |
| Elevated overview | O | Overview |

Walk straight from the pier through the open arch. Keep moving forward to climb and reach the balcony. The cottage is on your left, and the sea arch is east of the tower.

**For showing a friend, press O.** The fixed overview starts at `(25, 28, 49)`.

### Files and verification
- `Saltwick/Mason.lua` — native voxel construction.
- `Saltwick/Watch.lua` — movement, controls and beacon.
- `GUIDE.md`, `Prepare.txt` and `views.json` — reconstruction, landmark coordinates and camera poses.

I tested simultaneous walking and turning in both phone orientations, Reset and Overview, and completed the climb in a landscape guest. All 96 stair checks and 180 balcony floor checks passed. The final engine error check was clean.

**Known limitations:** The hosted browser ran slowly and occasionally displayed a platform prompt over the stick. Optional audio did not reliably load, and desktop mouse-drag verification was inconclusive. The arrow-key look controls are available as a fallback. The cottage is exterior-only.

All physical scenery uses native editable voxels. Lighting, atmosphere, water, foam and interface controls use standard engine features. Nothing was published.