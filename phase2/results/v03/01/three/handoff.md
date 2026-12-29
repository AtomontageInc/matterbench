**Brinewick is complete and playable.** The village includes five buildings, three bobbing fishing boats, a sheltered harbor, a festival square and two furnished interiors.

[Open the runnable build](dist/index.html) · [Read GUIDE.md](GUIDE.md)

### Controls

| Action | Desktop | Phone |
|---|---|---|
| Walk | WASD | Walk stick |
| Look | Mouse drag | Drag with a second finger |
| Overview | O | Overview |
| Return | O | Back |
| Reset | R | Reset |

**Press O for my preferred showcase view.** Each entry restores the same elevated southwest angle.

From the pier, follow the pennants to the square. Enter the blue Net Loft on the left or Rose Tea on the right. Follow the uphill path to the lighthouse, or take the western lane to the beach.

### Build and verification

Run `sh build.sh` to rebuild from the installed starter. Construction begins in `buildVillage()` in `main.js`. All procedural source remains editable. `GUIDE.md` includes landmark coordinates and live inspection through `brinewick.state`.

I tested fresh desktop, portrait and landscape previews, simultaneous touch walking and turning, reset, overview, both interiors and seven walking routes. The final geometry check found no invalid vertices, and the browser reported no errors.

**Limitations:** Wide views ran slowly in the preview environment. Physical-phone performance remains unverified. Shadows are cached, and collision uses simplified footprints. Water highlights, foam, atmospheric lighting and painted sign lettering use rendering effects.