Built **Kestrel Head**, an explorable Three.js lighthouse island at sunset, with 96 physical spiral steps, a complete wraparound balcony and an amber beacon rotating at 29.8° per second.

**[Launch the finished scene](dist/index.html)** · [Guide and landmark coordinates](GUIDE.md) · [Editable Three.js source](main.js)

### Controls

| Action | Desktop | Touch |
|---|---|---|
| Walk | WASD | Left stick |
| Look | Mouse drag or arrow keys | Drag with your other thumb |
| Reset | R | Reset |
| Overview | O | Overview |

Follow the pier and fenced trail through the lighthouse arch. Hold forward to climb, then walk through the brass doorway onto the balcony. The cottage is west of the tower, and Bell Point is behind it.

**For showing a friend**, press **O** for the elevated island view.

### Build and verification

Run `sh build.sh` to rebuild and `node verify.js` to repeat the geometry and navigation tests. The runnable site is in `dist/`.

I tested desktop controls, simultaneous two-finger movement and looking in both phone orientations, reset, overview, and the continuous ascent. The automated geometry test passed all 96 steps, the full balcony circuit and descent.

The cottage is exterior-only. Water, foam, atmospheric lighting and beam effects use shaders. Touch testing used browser emulation, and performance on physical phones remains unverified.