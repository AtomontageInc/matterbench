**Bellwater is built and saved.** Open `Scenes/InitScene` in Virtual Matter to explore the five furnished houses, connected lanes, flower-lined bridge, fountain and working windmill.

| Action | Desktop | Phone |
|---|---|---|
| Walk | WASD | Walk stick |
| Look | Left-click and drag | Drag with a second finger |
| Overview | O | Overview |
| Return | O again | Return |
| Reset | R | Reset |

Cross the bridge for the bakery on your left and fisher’s house on your right. Beyond the fountain are the orchard house and weaver’s cottage. Follow the central road to the mill.

**For showing friends**, press O for the elevated view from `(8, 27, 26)`.

The editable native Vox construction is in `Bellwater.lua`. [GUIDE.md](GUIDE.md) contains reconstruction commands, landmark coordinates and player-state inspection instructions. [views.json](views.json) records both camera poses. Sky, lighting, ocean effects and interface controls use standard engine APIs.

**Testing:** Verified simultaneous walking and turning in portrait and landscape guests, touch actions, keyboard controls, and mouse dragging. All 225 route-clearance checks passed. The final scene hierarchy reported clean with no engine errors.

The hosted browser occasionally displayed a performance warning and responded slowly. Physical phone hardware and a complete server restart remain unverified.