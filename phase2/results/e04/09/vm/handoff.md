**Two-player co-op is live and saved in InitScene.** Each guest gets a distinct animated voxel walker, an independent camera and a shared hunt tally.

### Play together

Open the same running town on two devices or in separate browser contexts.

- **Sun player** — cross Alder Bridge and bear left toward the gold crest at **(−4.15, 81.85, 10.62)**.
- **Moon player** — bear right toward the blue crescent at **(4.15, 81.85, 10.62)**.
- Collect both to crown the spring at **(0, 80, 1)**. Play again there to exchange roles.

| Action | Desktop | Phone |
|---|---|---|
| Walk | WASD | Walk stick |
| Look | Mouse drag | Drag with second finger |
| Collect, replay or use train | E | Labelled action button |
| Reset | R | Reset |
| Overview | O | Overview |
| Day/night | N | Night / Day |

**Verified** with independent portrait and landscape guests. Both transmitted movement and turning, collected their respective finds by touch and displayed **2/2**. I used developer positioning for the final approach to each pickup. Earlier route and control regression checks also passed.

**Known limitation:** Train rides and lighting remain individual to each guest. A partner riding the train can appear above the rails if your train is elsewhere.

The editable construction source is `Vale/Brindle Vale.lua`, beginning at `self:construct()`. `GUIDE.md` contains rebuild instructions, landmarks and the `Vale:team()` inspection command. Physical objects use native voxels. Lighting, sky, interface and transient particles use normal engine effects.

Press **O** for the preserved showcase overview. Both original camera poses remain unchanged in `views.json`.