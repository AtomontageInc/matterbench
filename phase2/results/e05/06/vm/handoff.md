Added **switchable day and night lighting** to Bellwater. Night brings moonlight, stars, illuminated windows, lantern-lined paths, a glowing fountain and a working locomotive headlamp.

### Controls

| Action | Desktop | Phone |
|---|---|---|
| Change time | N | Night / Day |
| Walk | WASD | Walk stick |
| Look | Mouse drag | Drag |
| Train actions | E | Labelled buttons |
| Overview | O | Overview |
| Reset | R | Reset |

**Best showcase:** Reset on Mill Bridge at `(0.32, 3.78, 19.5)`, switch to night and open Overview. Both original camera poses are preserved.

### Saved project

Load `Scenes/InitScene`. The new editable voxel fixtures are constructed by `Vale.lua` through its `Lamplight` layer. `Ramble.lua` controls native sunlight, ambient illumination, sky, point lights and spotlight effects. Rebuilding and inspection instructions are in `GUIDE.md`.

### Verification

Tested day/night switching, walking and turning in portrait and landscape guests. Verified the nighttime train ride, all five entrances, both bridges and all six tunnel journeys. Final engine diagnostics were clear.

The hosted browser occasionally displayed its performance tip over the controls and briefly lost its game surface during the final landscape reset check. The earlier portrait reset passed.