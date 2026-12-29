Added **Larkwater Station** and a working steam train with a passenger coach, animated wheels, steam, station clocks and an 18-metre journey to Falls.

![Larkwater railway](Postcards/Railway.jpg)

**To ride:** From arrival, hold **S** to reach the platform behind you. Press **E** to board, **Space** to depart, and **C** for the exterior train camera. At Falls, press **E** to disembark or **Space** to return.

| Control | Action |
|---|---|
| WASD / mouse | Walk and look |
| R | Reset player and train |
| O | Toggle original overview |
| F | Enter or leave cellars |
| H / M | Toggle interface / sound |

Load `Scenes/PlayScene.aeScene`, enter play mode with F8 if needed, and click the canvas. For a showcase view, board and press **C**, then **H**.

I tested both 18-metre journeys as a signed-out guest and rechecked the houses, bridges, tunnels and previous interactions. Engine diagnostics were clean. Browser performance varied, and audio loaded but wasn't auditioned.

The arrival and overview poses are unchanged. Editable source, reconstruction instructions and live-state inspection are in `Larkwater.lua` and `GUIDE.md`.