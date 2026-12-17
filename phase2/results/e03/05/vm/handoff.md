Added **four moving villagers** to Bellwater, each built from editable native voxels with animated limbs, distinct clothing and a recurring route.

| Resident | Where to find them |
|---|---|
| Bea, baker | Landing Bridge, station and Rose Bakery |
| Pip, postal carrier | Station, fountain and Crown Mill |
| Fern, apple seller | Apple House, fountain and Sun Loom |
| Otis, fisher | Kingfisher, pasture and Heron Bridge |

Reset at the arrival bridge to see Bea and Pip approach. Residents pause at destinations and greet passing visitors.

**Controls** remain WASD and mouse drag, R to reset, O for the preferred overview. Touch retains the walking stick, look drag and labelled action buttons. Train controls remain E, V and X.

**Saved** in `Scenes/InitScene`. The construction entry point is `Bellwater.lua`, with character geometry in `Bellwater/Folk.txt`. `GUIDE.md` includes coordinates, reconstruction instructions and live-state inspection. All physical additions use Vox. The interface and lighting retain their native APIs.

**Verification:** All four routes completed in simulation, and live guest readings confirmed moving voxel positions. All 2,556 route-clearance samples passed, along with the earlier house, tunnel, bridge and railway checks.

**Limitation:** The hosted phone browsers encountered loading and touchscreen errors, so I couldn't confirm the complete touch-control sequence after this update. Desktop input and physical handsets were also unverified.