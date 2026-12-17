**Gullhaven is saved and playable in `Scenes/InitScene`.** The village contains five buildings, three furnished interiors, three fishing boats, a sheltered harbor, and 28 editable native voxel groups.

### Controls

| Action | Desktop | Phone |
|---|---|---|
| Walk | WASD | Walk stick |
| Look | Mouse drag | Drag the scenery |
| Reset | R | Reset |
| Overview | O | Overview / Return |

### Explore

Walk straight up the pier into Bell Square. The red **Lantern Inn** is ahead, the yellow **Net Loft** is left, and the teal **Fish Hall** is right. All three are open. Follow the waterfront paths to the pilot’s house and striped lighthouse.

Press **O** for my preferred presentation view.

### Build and verification

`GUIDE.md` contains landmark coordinates, inspection commands, and reconstruction instructions. `Foundry.lua` is the voxel construction entry point. Run `Construct.txt` and then `Finish.txt` through server Lua when rebuilding from the starter. Camera poses are in `views.json`.

All solid scenery uses native Vox geometry. Water, sky, lighting, and interface elements use engine effects.

I tested simultaneous touch walking and turning in both orientations, touch actions, the desktop overview, and continuous movement through two interiors using the live controller. The final save succeeded with no reported script errors.

**Known limitations:** The hosted browser was intermittently very slow. Direct desktop walking and mouse-look testing remained incomplete. Boats were visible at their moorings, but their gentle rocking was unconfirmed. I did not perform a cold server restart or a physical-phone test.