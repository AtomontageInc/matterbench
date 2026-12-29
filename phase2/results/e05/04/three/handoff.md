Added the **Lakeshore Railway**, with two covered stations and a functioning red alpine railcar. Ride 20 metres over the lake, switch between cab and outside views, then disembark or return.

### Find the train

From the arrival bridge, turn right at the fountain and follow the station signs toward the sailboat. Turn left on the jetty and climb the steps beneath the clock.

| Landmark | World X, Z |
|---|---|
| Aldersee Station | 21.6, −5 |
| Pine Point Station | 21.6, −25 |

### Controls

| Action | Desktop | Phone |
|---|---|---|
| Walk and look | WASD + mouse drag | Stick + simultaneous drag |
| Board, call or start | E | Labelled action button |
| Change train view | V | Outside view / Cab view |
| Disembark | F | Get off |
| Overview / return | O | Overview / Return |
| Reset | R | Reset |

**Best showcase:** Press O for the preserved village overview, or switch to Outside view during the journey.

### Build and verification

- Runnable entry is `dist/index.html`. Rebuild with `sh build.sh`.
- Editable Three.js construction starts in `src/main.js`. Railway geometry and movement are in `src/rail.js`.
- `GUIDE.md` includes directions, developer inspection and repeatable tests. Sign lettering, water shading and synthesized bell audio are non-geometric effects.

Both phone orientations passed browser touch tests, including simultaneous walking and turning. The 20-metre journey, return trip, train recall, all five houses, six tunnel routes and both river crossings passed the final checks.

Physical phone hardware and audible bell playback remain unverified. Boarding places you directly in the driving cab, and the train brakes automatically at each terminus.