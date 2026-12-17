Added and saved **three connected underground galleries** beneath Bellwater. All five houses, the river, bridges and original camera poses remain in place.

### Explore the tunnels

Follow the white chevrons above these entrances.

| Building | Stair entrance (X, Y, Z) | Route |
|---|---|---|
| Apple House | −10, 1.68, −8 | Red |
| Crown Mill | 0, 1.68, −16.8 | Gold |
| Sun Loom | 10, 1.68, −7.65 | Blue |

Walk down the stairs and follow the illuminated runners. The central junction is at **(0, −1.85, −23)**. No teleportation is required.

### Controls

- **Desktop** — WASD, left-drag to look, R to reset, O for overview.
- **Phone** — Walk stick, simultaneous look drag, Reset and Overview buttons.

Press **O** for the preserved elevated showcase view.

### Build and verification

Open **Scenes/InitScene** to play. The editable construction source is `Bellwater.lua`, with tunnel geometry in `Bellwater/Tunnels.txt`. `GUIDE.md` contains reconstruction commands, landmarks and live-state inspection instructions.

All physical additions use native Vox geometry. Lighting, atmosphere, ocean and interface use their normal engine APIs.

The final build passed 468 tunnel probes, 22 client movement waypoints and the previous house and bridge checks. I tested both phone orientations in signed-out browser guests. The portrait player briefly lost its display during reset, although its state confirmed the reset succeeded. Thin green seams remain beside the mill portal. Physical handsets, desktop input and a full scene restart were not retested for this update.