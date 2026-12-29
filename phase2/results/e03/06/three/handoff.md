Added **day and night lighting** while preserving the original arrival and overview cameras.

- Press **N** or tap **Night / Day** to switch.
- **WASD** or the touch stick walks. Drag to look.
- **O** toggles Overview. **R** resets while keeping the selected lighting.
- **E** boards or starts the train. **F** leaves it. Touch buttons appear alongside the carriage.

Night features moonlight, stars, illuminated windows, lantern-lit paths, bridge lights and a moving train headlamp. Try **N**, then **O** for the nighttime village view.

The runnable site is in `dist/index.html`. Rebuild with `sh build.sh` and verify with `sh test.sh`. Editable lighting source, world coordinates, shader effects and inspection instructions are documented in `GUIDE.md`.

**Verification:** Automated lighting, walking, bridge, tunnel, railway and NPC tests passed. Desktop nighttime views and portrait touch walking, turning and switching were verified. The landscape preview timed out, so I couldn't confirm the final landscape build or complete every touch retest. Local lights use approximate falloff without individual shadow maps.