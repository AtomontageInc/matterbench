Built **Eider Light** and synced the runnable project and editable voxel source.

The island includes a striped lighthouse, 80 physical spiral steps, a complete balcony, twin amber beams rotating at 27°/second, a caretaker’s cottage, pier, dinghy and coastal planting.

| Action | Desktop | Touch |
|---|---|---|
| Walk | WASD | Walk stick |
| Look | Mouse drag or arrows | Drag the view |
| Climb / descend | W / S | Stick up / down |
| Overview | O | Overview |
| Reset | R | Reset |

**Start at the pier and walk straight ahead.** Enter the arch and keep moving forward to climb and reach the balcony. The cottage is on your left. Press **O** for my preferred showcase view.

### Loading and source

Open the current Virtual Matter project in guest play. Construction runs automatically through `Skerry Works.lua`. All physical scenery uses native Vox geometry. The ocean, sky, lighting and interface use engine effects.

`GUIDE.md` contains rebuild instructions, landmark coordinates and live-state inspection commands. `views.json` contains both camera poses.

### Verification

I tested simultaneous walking and turning in portrait and landscape browser emulation, touch Reset and Overview, keyboard shortcuts, and the complete ascent and descent through the client movement code. All 80 stair geometry checks passed.

**Known limitations:** The hosted browser rendered slowly and sometimes stalled while streaming. Physical-phone performance and a cold server restart remain unverified. The cottage is exterior-only. The final stair-clearance adjustment was verified in the editor, without another fresh guest run.