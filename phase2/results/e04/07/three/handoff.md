Added **Fountain Hunt**, a cooperative scavenger hunt for two players, alongside the switchable nighttime lighting.

### Play together

Open the game on two devices or browser pages using the supplied host. Wait for **2 online**. Each player receives a different assignment.

| Find | Location | World coordinates (X, Y, Z) |
|---|---|---|
| Sun | Pumpkin cart beside Willow Mill | −3.64, 2.10, 5.51 |
| Moon | Outdoor table at the Stag Inn | 3.88, 1.83, 5.46 |
| Shared reward | Village fountain | 0, 2.96, −2 |

Follow the direction arrow and collect your assigned find. Both players see the shared progress and restored fountain.

### Controls

| Desktop | Touch |
|---|---|
| WASD and mouse drag | Walk stick and drag to look |
| G | Collect |
| H | Hunt again — both players vote |
| N | Day / Night |
| R | Reset |
| O | Overview |
| E / V / F | Train action / camera / leave |

For a demonstration, complete the hunt, switch to night and press **O** for the illuminated village overview.

### Build and verification

- Runnable entry is `dist/index.html`. Rebuild with `sh build.sh`.
- Construction starts in `main.js`. Editable hunt geometry is in `relics.js`, with shared state in `hunt.js`.
- `GUIDE.md` includes directions, rebuild instructions and developer inspection through `town.hunt` and `town.player`.

Verified two-player collection, role restrictions, late joining, synchronized completion and replay. Tested portrait and landscape touch controls, nighttime lighting and the train. Geometry checks passed for the existing houses, bridges, tunnels, villagers and both collectibles. The final fresh preview reported no WebGL errors.

**Limitations:** Cooperative play requires the supplied `/room` relay. Progress lasts while a participant remains connected. Physical phones were not tested. Sky, atmospheric glow, water reflections and interface effects use shaders or browser UI.