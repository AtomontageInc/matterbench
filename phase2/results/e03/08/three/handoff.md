Added **Copper Court**, a new district with three enterable workshops, a swinging belfry, a spinning pottery wheel and a lantern-lit square. The original town and both camera poses are preserved.

**Explore** — Cross Mill Bridge, take the left fork and follow the Copper Court sign behind the watermill. The district centres on **(−23.22, −3.5)** in world X/Z coordinates.

**Controls**
- **WASD** walk, mouse drag to look
- **O** overview, **R** reset, **N** day/night
- **E** board/start train, **F** leave, **H** scavenger-hunt actions
- On phones, use the walking stick, simultaneous look drag and labelled buttons.

Press **N**, then **O** for my preferred overview.

**Build** — Run `sh build.sh` and load `dist/index.html` through the project preview. Editable construction is in `src/court.js`, called by `src/world.js`. `GUIDE.md` contains landmark coordinates, inspection instructions and rebuild details.

**Verified** — The automated suite passed, including all three new interiors and earlier activities. I visually checked desktop and both phone orientations, including simultaneous touch movement, turning and the night overview. Physical phones were not tested.

All new scenery uses Three.js geometry. Lamp haze, lighting shaders and interface graphics remain visual effects. The upper belfry and cupola are decorative.