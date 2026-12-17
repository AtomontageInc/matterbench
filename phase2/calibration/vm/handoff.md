**Eider Light** is built, saved and running in Virtual Matter. It's a sunset coastal station with a rotating beacon, 96-step spiral staircase, walkable gallery, furnished cottage and rocky coastline.

### Play
Open `Scenes/Eider Light.aeScene`, press **F8** if in editor mode, then click the view.

| Control | Action |
|---|---|
| WASD | Walk |
| Mouse or arrows | Look around |
| Shift | Walk faster |
| V | Toggle aerial overview |
| H | Hide the controls |
| R | Return to the pier |

Follow the pier upstairs. Turn right through the lighthouse arch and hold **W** to climb. Continue through the lantern-room opening onto the balcony. The left path leads to the cottage.

**Best showcase view:** Press **V**, then **H**, and let the beam sweep across the sunset.

### Source and verification
`Skerry.lua` contains the construction and interactive systems. `Eider Light.md` documents reconstruction, editable assets and repeatable tests.

I verified multiple live views, reloaded the saved scene twice, checked all 26 voxel assets, and simulated the climb, balcony circuit and descent. Engine diagnostics are clean.

No player client was connected, so physical keyboard input, HUD layout, audio and volumetric lighting remain unverified. Minor sky seams and voxel-detail changes are visible. The hosted starter terrain was excluded from local fetching, but the complete island assets are mirrored.

Nothing was published.