**Vesper Light is ready.** The playable site is in `dist/index.html`, with editable source in `src/` and instructions in `README.md`.

### Controls

| Key | Action |
|---|---|
| WASD / mouse drag | Walk and look around |
| Shift | Run |
| G | Guided walk from pier to balcony |
| O | Toggle overview camera |
| N | Switch between sunset and night |
| M | Toggle ambient sound |
| E | Ring the fog bell when nearby |
| H / R | Hide controls / return to pier |

Follow the lanterns uphill and enter the open tower door. Hold **W** to climb the 96-step spiral and continue onto the balcony. **S** reverses the climb. The cottage opens automatically when approached. Look for puffins beyond the tower.

**My preferred showcase view:** Press **O** at sunset, then **Space** to pause the orbit. Drag to frame the island, scroll to zoom, and press **N** to reveal the night sky.

### Build and verification

Run `npm run build` to regenerate the static site. All runtime assets are bundled locally.

I tested the arrival, movement, cottage interior, ascent, balcony, descent, overview and night lighting in Chromium. The final console check returned no errors.

Software WebGL preview performance was relatively slow. Resolution adapts during movement, and small decorative objects can overlap the player. I tested the sound toggle but couldn't verify audio playback by ear.