# Give the camera two seconds

Use this rule for a new Virtual Matter still. After the scene is visible, release movement, finish the turn and hold the final pose for **at least two seconds** while the game keeps rendering. Start the wait again after changing the camera, zoom, player, layout or scene. Voxel levels of detail (LODs) can arrive after the first frame.

Compare a nearby edge with a distant roofline or tree. If detail is still coarse or changing, record the limitation. Keep both pictures and check a live guest at the same viewpoint as a separate diagnostic. Do not sharpen an image, rewrite the scene or pick whichever frame looks better. A fixed delay cannot guarantee that streaming has finished.

## Live player

Keep the same guest connected. In `project.guest`, put `wait_ms: 2000` on the request **after** the last action. Use a longer wait during initial loading. If the surface is missing, record that and wait without repeating the action or reloading. In an independent Playwright observer, use `page.wait_for_timeout(2000)` after input and before `page.screenshot()`. Keep the browser running during the wait. Do not lengthen a swipe, key press or joystick hold.

## Posed editor capture

With CLI 0.10.0, the screenshot request itself sets the pose. Use one render to request that view, wait two seconds after it returns, then request the identical camera and save the second frame. The editor may not retain the camera between calls. A connected guest is the check for what a player actually sees.

From the repository root with an authenticated CLI and **your own** synced project, substitute its path and the creation's submitted camera coordinates.

```sh
python3 -I matterbench/vm_capture.py --project "$MY_PROJECT" \
  --at=0,3.24,17.1 --rot=0,3,0 --out evidence/arrival.png
```

The [helper](../matterbench/vm_capture.py) writes the first response to `evidence/warmup/arrival.png` and the second to `evidence/arrival.png`. It prints the actual pause and both SHA-256 values. File contents stay as delivered, including when a CLI returns JPEG bytes for a PNG filename. Use a fresh output name per view. Do not retry an uncertain operation. Keep any partial results. The local adapter uses the same procedure for overview, ground and detail views.

With a plain `project.capture` tool, send the same numeric `at` and `rot` twice with the two-second pause in between. Keep a client selected if using its camera. An object target can move between requests. The procedure below handles this wait in the tool so agents do not need to count seconds themselves.

## Creator tools for a new comparison

Registration 03 fixes the original creator tools. Its creation times, original pictures and visual preference pairs keep their original definitions. The two-second observer rule was introduced after the E03 final paired views on 17 December 2026. A later guest check can therefore have a longer wait than an earlier measurement. Preserve exact waits in the trace and report this difference. Never move a first-visible timestamp to the later capture or add the wait to a timed movement or beam measurement.

For the next comparison, prepare a **separate working copy** outside this repository. This command installs the delay and instructions in the editor and guest tools. It does not start a trial, change the existing protocol or require credentials.

```sh
draft="$(mktemp -d)"
cp -R phase2/registration-voxel/. "$draft/"
cp matterbench/vm_capture.py "$draft/"
git -C "$draft" apply "$PWD/phase2/settled-views.patch"
```

Review [the change](settled-views.patch) and the [release comparison guide](RELEASES.md). The editor tool preserves the first frame in private telemetry and gives the second frame to the creator. Guest images get a two-second floor after input. Longer requests and actions without images keep their original waits. The Three.js tools are unchanged.

This is a draft. The old launcher should reject it until the new condition is explicitly registered. Give it a new ID, describe the changes, include the updated `project.py` and added `vm_capture.py` in its manifest, publish the new hashes and record clock overhead before any scored exposure. Never replace the registered files or combine results across different capture policies without reporting the difference.
