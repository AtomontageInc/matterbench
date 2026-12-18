Added **Bellwater Station** and **the Marigold**, a working steam train with rotating driving wheels, connecting rods and an open passenger coach.

The train makes a **62-metre round trip** in 30 seconds, passing the orchard and mill.

### How to ride

The station is directly behind the original arrival view. Turn around or walk backwards up the station steps.

| Action | Desktop | Phone |
|---|---|---|
| Walk | WASD | Walk stick |
| Look | Mouse drag | Drag |
| Board, start, exit | E | Labelled action button |
| Reset | R | Reset |
| Overview | O | Overview |

The platform is at **(0, 3.13, 28.5)**. The train runs along Z = 31 between its western and eastern turnarounds.

### Saved and tested

Load **Scenes/InitScene** to play. All physical additions use editable native voxels. Lighting, atmosphere and controls use engine APIs. `GUIDE.md` documents reconstruction through `Vale.lua`, `Build.txt` and `Save.txt`.

I tested walking, turning, boarding, starting, riding and exiting in portrait and landscape guests. The existing bridge, house and tunnel checks passed. Final diagnostics were clear.

The original overview remains unchanged, so the new station sits outside its frame. For the best railway view, turn around on the arrival bridge. The hosted browser’s performance tip may temporarily obscure the walking stick until dismissed.