Added **the Salt Road**, a walkable underground tunnel network connecting the bakery, weaver’s house and clockmaker’s workshop. All five houses, both bridges and the original camera poses remain in place.

### Explore

Enter the clockmaker’s workshop beneath the tower. Turn left just inside the doorway and descend the gold-marked stairs. Follow the coloured passages.

| Destination | Colour | Stair entrance (X, Y, Z) |
|---|---|---|
| Bakery | Red | −10.14, 2.23, 8.94 |
| Weaver | Blue | 6.99, 2.23, 4.29 |
| Clockmaker | Gold | −3.24, 2.23, −12.8 |

The underground clock junction is at **(−3.24, −7.33, −25.1)**.

### Controls

- **Desktop:** WASD to walk, left-drag to look, R to reset, O for the showcase overview.
- **Phone:** Walk stick and simultaneous drag-to-look, with labelled Reset and Overview buttons.

### Saved project

Load **Scenes/InitScene** and enter play. All physical construction uses native editable voxels. Lighting, atmosphere and interface elements use engine APIs.

`GUIDE.md` contains directions, inspection commands and reconstruction instructions. The construction entry point is `Vale.lua` through `Build.txt`, followed by `Save.txt`.

### Verification

All six underground routes passed the automated walking checks, alongside both bridges and all five entrances. I tested simultaneous walking and turning, reset and overview in fresh portrait and landscape guests. Final diagnostics reported no errors.

The three connected rooms exchanged their beds for staircases. The hosted browser’s performance tip can temporarily obscure the walking stick until dismissed. I did not manually traverse every route using touch.