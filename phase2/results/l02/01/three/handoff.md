**Gannet Rock is ready to explore.** The runnable Three.js site is in `dist/index.html`, with editable procedural source in `main.js`.

- **Desktop** — WASD to walk, mouse drag or arrow keys to look, R to reset, O for the elevated overview.
- **Phone** — Move with the left stick and drag with another finger to look. Tap Reset or Overview.
- **Climb** — Follow the stone path from the pier to the open red door at `(-4, 5.5, 0)`. Keep moving forward up the 90-step spiral and onto the wraparound balcony.

Press **O** for my preferred showcase view. The amber beacon rotates at approximately 24° per second.

**Rebuild** with `sh build.sh`. [GUIDE.md](GUIDE.md) contains landmark coordinates, construction details, shader effects and developer-console inspection commands.

**Verified** in Chromium on desktop, portrait and landscape, including simultaneous touch movement and turning, reset, overview, staircase traversal and balcony clearance. Browser diagnostics were clean.

The touch preview ran slowly, and physical phone performance remains unverified. The cottage is an exterior landmark, and some small decorative objects allow movement through them.