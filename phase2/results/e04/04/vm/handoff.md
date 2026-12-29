Added **Brindle Station** and **The Firefly**, a green steam train with an open passenger coach. It travels 15 metres each way to Shepherd’s Halt.

### Take the train
Turn around from the arrival view and follow the fenced lane up the station steps.

- **Desktop:** WASD to walk, mouse drag to look, **E** to board, start and get off. **R** resets and **O** toggles the overview.
- **Phone:** Use Walk and drag simultaneously. Tap **Board**, **Start train** and **Get off** as prompted. Reset and Overview remain available.

| Landmark | World coordinates |
|---|---|
| Brindle Station | (0, 81.2, 30.39) |
| Firefly coach | (0, 81.22, 33.2) |
| Shepherd’s Halt | (15, 81.2, 30.39) |

### Saved build
Load **InitScene**. Construction lives in `Vale/Brindle Vale.lua`, under `self:construct()`, `station()` and `train()`. `GUIDE.md` contains rebuilding and inspection instructions.

All physical additions use editable native voxel geometry. Steam, lighting and interface use standard engine effects. The original overview and arrival poses remain unchanged.

### Verification
- All 1,718 railway clearance samples and 1,377 underground samples passed.
- Both bridges and existing walking routes passed regression checks.
- A fresh landscape guest boarded and started the train using touch. I verified 11.15 metres of live travel.
- Full round trips passed simulated desktop and phone controls. The new train controls remain unverified in a live portrait guest.

Each guest controls an independent train journey.