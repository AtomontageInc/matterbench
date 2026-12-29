Built **Kestrel Head**, a playable Three.js lighthouse island with a 120-step spiral staircase, full circular balcony, caretaker’s cottage, fishing pier, coastal planting, puffin colony and working telescope.

**[Open the playable build](dist/index.html)** · [Guide and landmark coordinates](GUIDE.md) · [Editable Three.js source](main.js)

### Controls

| Action | Desktop | Phone |
|---|---|---|
| Walk | WASD | Walk stick |
| Look | Mouse drag or arrow keys | Drag with another finger |
| Climb, descend or use telescope | E | Labelled gold button |
| Overview | O | Overview |
| Reset | R | Reset |

Follow the stone path from the pier through the open lighthouse door. Select **Climb stairs**, then walk straight onto the balcony. The climb follows the physical staircase automatically, with free looking and a turn-back control.

**For showing friends**, press O for the elevated island view. The amber beacon rotates at a measured 25.8° per second.

### Build and verification

Run `sh build.sh` from the starter project root, then load `dist/index.html`. The procedural construction entry point is `main.js`. The tower stands at `(0, 5, 0)` and the balcony at elevation `21.8`. GUIDE.md includes all landmark coordinates and developer inspection instructions.

I tested desktop controls, portrait and landscape touch controls, simultaneous walking and turning, climbing, descending, telescope use and the complete balcony circuit. Fresh previews reported no browser errors.

The cottage is exterior-only. Touch testing used the supplied browser emulation, and performance on physical phones remains unverified. Water, atmospheric lighting, foam and beacon glow use procedural effects. All physical scenery remains editable Three.js geometry.