Added **Lantern Hall**, a walkable underground tunnel network connecting three existing houses. All five houses, the river, both bridges and the original camera poses remain in place.

### Explore the tunnels

From the arrival bridge, enter any building marked **Tunnels** and walk down its staircase.

| Entrance | World X, Z | Route colour |
|---|---|---|
| Millbrook Bakery | −7.32, 10.76 | Red |
| Angler’s Rest | 7.51, 10.28 | Turquoise |
| Clockmaker’s House | −0.60, −8.25 | Gold |

The passages meet beneath the fountain at **(0, −4.4, 0)**. Illuminated signs, coloured floor markings and distance indicators guide you between exits.

### Controls

- **Desktop:** WASD to walk, mouse drag to look, O for overview and return, R to reset.
- **Phone:** Walk stick and simultaneous drag to look, with labelled Overview, Return and Reset buttons.

Press **O** for the preserved showcase view.

### Build and verification

The runnable site is in `dist/index.html`. Rebuild with `sh build.sh`. Construction starts in `src/main.js`, with editable tunnel geometry in `src/cellars.js`. Lantern illumination uses a shader, and sign lettering uses canvas textures.

All six tunnel routes, five house entrances and both river crossings passed movement checks. Portrait and landscape browser touch tests passed, including simultaneous walking and turning. No console errors were reported.

Physical phone hardware remains untested. Collision uses simplified boundaries around decorative details.

`GUIDE.md` includes directions, coordinates, developer inspection instructions and repeatable tests.