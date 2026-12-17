Created **Brindle Beck**, a walkable rural village with five distinct homes, a working windmill and waterwheel, connected lanes, gardens and animated wildlife.

**[Open the village](dist/index.html)** · [Read GUIDE.md](GUIDE.md)

| Control | Action |
|---|---|
| WASD | Walk |
| Mouse drag or arrow keys | Look around |
| Shift | Walk faster |
| E | Read a doorstep note |
| M | Toggle ambient sound |
| R | Return to the bridge |
| O | Toggle the elevated overview |
| H | Hide the interface |

**Recommended tour:** Cross the bridge, take the left fork past the dyer and orchard, continue to the windmill, then return past the beekeeper and bakery. Press **O**, then **H**, for my preferred presentation view.

**Build:** Run `sh build.sh` from the project root. Editable source is in `src/`, with the complete static build in `dist/`.

**Verified:** Chromium at 1280 × 720, movement, mouse looking, all five doorstep routes and notes, reset, repeatable overview and interface hiding. No console errors were reported.

**Limitations:** The houses are exterior-only. Software WebGL remains slower than ideal, so movement uses adaptive rendering quality. I tested the sound toggle but couldn't verify audio playback by ear.