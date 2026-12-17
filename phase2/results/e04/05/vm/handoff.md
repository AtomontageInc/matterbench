Added **three animated villagers and a dog** to Brindle Vale. They follow distinct routes, pause at landmarks, wave and step aside when there’s room.

| Resident | Where to find them |
|---|---|
| Nell, the post carrier | Alder Bridge, station and Honeystone |
| Bram, the baker | Bakery, Herb Cottage and Clock House |
| Ida, the florist | Honey Lodge, fountain and the Loom |
| Pip, the dog | Between Alder Bridge and the fountain |

Press **R** to see their rounds begin. Watch for Nell’s blue cap and Pip’s red collar.

### Controls
- **Desktop:** WASD to walk, mouse drag to look, E for train actions, R to reset, O for the elevated overview.
- **Phone:** Walk stick and simultaneous look drag, with labelled train, Reset and Overview buttons.

### Saved build
Load **InitScene**. All 37 character parts are editable voxel assets. Construction starts in `Vale/Brindle Vale.lua` through `self:construct()`, `residentModel()` and `pupModel()`.

`GUIDE.md` includes reconstruction instructions, landmark coordinates and live inspection using `print(Vale:locals())`. Both original camera poses remain unchanged.

### Verification
All 4,641 resident route samples passed alongside the train, tunnel and bridge checks. A fresh portrait guest confirmed simultaneous walking and turning, overview, reset and NPC movement.

The hosted phone player ran slowly. Landscape passed simulated controls but was not retested in a fresh guest this round. Character animation uses native voxel transforms. Existing lighting, interface, fountain spray and steam remain standard engine effects.