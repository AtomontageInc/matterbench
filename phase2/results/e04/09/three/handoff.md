Added **two-player exploration** to Alderbeck. Players can see each other walking, share hunt progress, wave and ride the same train.

**Join:** Open the game on two devices using the supplied host. Wait for **2 online**, then walk apart from the shared starting position on Stone Bridge `(0, 0.175, 18.1)`.

- **Sun** collects from the mill cart at `(-3.64, 2.097, 5.51)`.
- **Moon** collects from the inn table at `(3.88, 1.829, 5.46)`.
- Both contributions restore the fountain at `(0, 2.96, -2)`.

**Controls:** WASD and mouse drag, or Walk stick and simultaneous look drag. Q waves, G collects, H votes to replay, N changes lighting, R resets, O opens Overview, and B switches to Copper Row. E operates the train, V changes its view and F disembarks. Touch equivalents are labelled on screen.

**Build:** Run `sh build.sh` and load `dist/index.html` through the supplied host. Editable construction starts in `main.js`, with the new character geometry in `players.js`. `GUIDE.md` includes directions, coordinates and developer inspection commands.

**Verified:** Two independent connections, shared 2/2 completion and replay, portrait and landscape touch movement, overview, lighting, train synchronization and geometry checks. The final wave animation adjustment was not reverified on the receiving screen. Slow browsers can still affect movement smoothness.

The original arrival and overview cameras remain intact. For showing a friend, try **O**, then **B**, then **N** for Copper Row at night. Lighting, atmosphere, water effects and interface remain shader or browser-based. All player characters are editable Three.js geometry.