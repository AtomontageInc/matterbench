Added switchable **day and night lighting** to Aldersee, with moonlight, illuminated windows, street lanterns, festival lights, stars and water reflections. The original arrival and overview camera poses are preserved.

**Try N, then O** for my preferred nighttime overview.

| Action | Desktop | Phone |
|---|---|---|
| Walk and look | WASD + mouse drag | Walk stick + second-finger drag |
| Change lighting | N | Night / Day |
| Overview | O | Overview / Return |
| Reset | R | Reset |
| Board or start train | E | Labelled train button |
| Change train view | V | Outside / Cab view |
| Get off | F | Get off |

Reset retains your selected lighting.

From Millbrook Bridge `(0, 22.9)`, follow the illuminated road to the fountain `(0, 0)`. Head west to Shepherd’s Arch `(-22, 2)` or east to the station `(21.6, -5)`.

**Build:** Run `sh build.sh` and serve `dist/index.html`. Editable construction starts in `src/main.js`, with the lighting system in `src/night.js`. `GUIDE.md` includes routes, coordinates and developer inspection instructions.

**Testing:** Checked desktop views, portrait and landscape touch controls, nighttime train travel, bridge crossings, tunnels and resident routes. Touch testing used the project browser emulator, not physical phones. The final desktop recheck was still pending at handoff.

Local lamp illumination uses baked falloff without individual lamp shadows. Sky, glow and water reflections use shader-based effects. Physical scenery remains editable Three.js geometry.