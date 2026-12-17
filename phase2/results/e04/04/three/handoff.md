Added **The Orchard Local**, a working steam train connecting Alderbeck Station and Orchard Station along the riverbank. Each journey covers **16.7 metres**.

### Take a ride
Walk backwards from the original arrival view for about 1.5 seconds to reach the station.

| Desktop | Touch |
|---|---|
| WASD + mouse drag | Walk stick + drag to look |
| E | Call, board or start train |
| V | See train / Inside train |
| F | Leave train |
| O | Overview / Return |
| R | Reset |

For the best demonstration, ride to Orchard inside the carriage, then switch to **See train** for the return journey.

### Build and verification
- Runnable site saved in `dist/index.html`.
- Rebuild with `sh build.sh`.
- Editable railway geometry lives in `railway.js`, constructed from `main.js`.
- `GUIDE.md` includes landmark coordinates, controls and live inspection using `town.player` and `town.train`.

Both stations sit at Z 23.71, with Alderbeck at X 0 and Orchard at X −16.7.

Desktop, portrait and landscape browser tests passed, including simultaneous touch walking and turning, boarding, starting, riding and disembarking. Geometry checks passed for the railway, five houses, both bridges and underground routes. No browser errors were reported.

The original arrival and overview cameras are preserved. The train uses an automatic two-stop service with a fixed passenger position. Physical phone hardware was not tested. Sky, water shading, lighting and interface elements retain their existing non-geometric effects.