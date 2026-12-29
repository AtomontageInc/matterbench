Added **live two-player co-op**. Open the game in two independent browsers on the same project host. Sun and Moon connect automatically, see each other’s animated characters and share the hunt tally.

**Play together**
- Cross Mill Bridge. Sun goes left to the watermill at (−3.62, 6.67). Moon goes right to the bakery at (3.62, 6.76).
- Collect both relics to restore the fountain crest.
- Use **WASD** and mouse drag, **H** to collect, **N** for lighting, **O** for overview and **R** to reset. Train controls remain **E/F**. Phones have labelled touch controls.

**Verified:** Independent portrait and landscape players saw each other move, collected different relics and both reached 2/2. Simultaneous walking and turning worked. Automated regression tests passed.

The preview experienced occasional stalls. Physical phones and simultaneous train rides remain unverified.

**Build:** Run `sh build.sh` and load `dist/index.html` through the project preview. Multiplayer uses `/room`. Editable avatars and connection logic are in `src/companions.js`, `src/people.js` and `src/team.js`. `GUIDE.md` includes inspection instructions and landmarks.

The original cameras are preserved. Press **N**, then **O**, for my preferred overview.