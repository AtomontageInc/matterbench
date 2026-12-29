Completed Alderbeck’s **autumn harvest art pass** while preserving the original town, activities and camera poses.

The town now has warmer daylight, softer shadows, textured timber and stone, autumn foliage, embroidered hunt banners, richer flower boxes, swallows, drifting leaves, chimney smoke, fireflies and improved river reflections.

**Best views**
- Press **R** for the original arrival on Stone Bridge `(0, 0.175, 18.1)`.
- Press **O**, then **N**, for my preferred nighttime overview.
- Press **B** while in Overview to see Copper Row.
- Walk north to the fountain `(0, 0, −2)` and turn east for the observatory.

**Controls:** WASD and mouse drag, or the Walk stick and simultaneous look drag. Q waves, G collects, H votes to replay, E operates the train, V changes train view and F disembarks. Touch equivalents remain available.

**Build:** Run `sh build.sh` and load `dist/index.html` through the project host. Editable construction starts in `main.js`. The new artwork lives in `autumn.js`, `breeze.js` and `pigments.js`. `GUIDE.md` includes landmarks, rebuild instructions and developer inspection commands.

**Verified:** Both phone orientations, simultaneous walking and turning, shared 2/2 hunt completion, waving, replay, the 16.7-metre train journey, tunnel views and automated geometry checks. Browser diagnostics returned no errors.

The new scenery and moving objects use Three.js geometry. Sky, haze, lighting, surface colour variation and water highlights use shaders. Performance on physical phones remains unverified.