Built and saved **Brinewick Bay**, a playable fishing village with five furnished, walk-in buildings, three gently bobbing boats, a striped lighthouse, a sheltered harbor and a connected market square.

**Load** `Scenes/PlayScene.aeScene` in Virtual Matter and enter play mode.

| Control | Desktop | Phone |
|---|---|---|
| Walk | WASD | Walk stick |
| Look | Left-drag or arrow keys | Drag with another finger |
| Reset | R | Reset |
| Overview | O | Overview / Return |

Walk straight from the pier to the Lantern Inn. Follow the sandstone paths to the other four interiors. The lighthouse stands on the eastern breakwater.

**Showcase view:** Press O for the elevated southwest overview. Both camera poses are recorded in `views.json`.

The editable Vox construction source is in `Harbor Works.lua`. `GUIDE.md` and `Construction.txt` contain landmark coordinates, reconstruction commands and live-state inspection instructions. Water, atmosphere, lighting and interface use native engine effects.

**Testing:** Verified simultaneous walking and turning, overview and reset in portrait and landscape guests. A live controller test reached all five interiors. Desktop W movement was confirmed, but intermittent browser failures prevented complete desktop mouse verification. The host's optional performance notice can obscure controls until dismissed. Final engine diagnostics reported no script errors.