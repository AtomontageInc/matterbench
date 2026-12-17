Added **four animated villagers and a sheepdog** to Alderbeck, all built from editable Three.js geometry.

- **Lina** carries flowers between the bakery and Stone Bridge.
- **Otto** delivers mail between the inn and railway station.
- **Bea** carries fresh bread through the village square.
- **Pip** transports apples across Orchard Bridge.
- **Bramble** trots around the fountain and stops to sniff along the way.

Villagers glance toward you, greet you and pause at their destinations.

### Controls and sightseeing

| Desktop | Phone |
|---|---|
| WASD and mouse drag | Walk stick and drag to look |
| R | Reset |
| O | Overview |
| E | Call, board or start train |
| V | Switch train view |
| F | Leave train |

Press **R** for my preferred arrival view, with Lina, Otto and Bramble approaching along the bridge. Press **O** to watch their routes from above. Both original camera poses are preserved.

### Build and verification

- Runnable entry is `dist/index.html`. Rebuild with `sh build.sh`.
- `main.js` calls `residents()` in `villagers.js`.
- `GUIDE.md` contains route coordinates and inspection instructions. Run `console.table(town.villagers)` in developer tools.

Desktop and both phone previews passed. I tested simultaneous touch walking and turning, reset, overview and train travel. Geometry checks passed for 1,042 route samples, all five houses, both bridges and the tunnels. No browser errors were reported.

Physical phone hardware remains untested. The figures use translucent contact shadows alongside the existing atmospheric and lighting effects.