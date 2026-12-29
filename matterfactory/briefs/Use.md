# Operating @@KEY@@

Keep the files for this edition together. They use one set of asset IDs. Use a disposable Virtual Matter iteration 80 project and a matching engine and SDK. The factory uses a private, isolated Studio with a separate player.

## Try it

In MatterFactory choose Play. You can also import the complete play.zip into a clean project by copying its Montage contents, including paired .zma sidecars, before opening the @@KEY@@ scene. The sample player owns the camera and disables the starter FPS in this test scene. It belongs in its own project. Do not mix the demo scene with an existing game or import two copies of the same files.

- Move with WASD or the left thumb stick. Look with the mouse or drag on the right while walking.
- E or left click uses the object. Its touch button does the same. Press and hold for a spring. Tap again to close, stop, or dismount.
- For a ride, mount near the saddle. Use W to accelerate and A or D to steer. Release to coast. Use Space, S or Brake to stop before stepping off. The pedal vehicle uses a flat test track.
- J or the sound button plays the cue. O or View switches to a high view. R or Reset restores the start.

## Put just the object in a game

Use object.zip from a successful bake. It contains the native .aePrefab, editable .am volumes, script and sound dependencies and their .zma sidecars. Keep the Montage-relative paths and sidecars. Insert the prefab in your scene. The game supplies its own controls, camera, rider and permission checks. Each instance has its own state.

On the server get the rig with `local rig = object:FindScript("MF Rig")`. Once rig:bind() returns true, use the following interface.

- Send each press and release with rig:interact("use", down, playerX, playerZ). Pass actual player coordinates in the root's unscaled local frame. Tell the game which player owns the interaction and validate their distance and input on the server. Assign only one driver.
- Use "cue", "brake" and "reset" in the same way. On disconnect release held inputs and reset the driver.
- Every tick, call rig:drive(dt, throttle, steering, heading, boundary). Throttle and steering are in [-1,1]. Heading is in radians. A nil boundary removes the square track limit. The result holds mounted, speed, yaw, travelled, x, z, amount and other state. Position the rider from this state. For stationary objects pass zero for throttle, steering and heading.
- +Y is up. +X is forward. The model contains brush geometry and kinematic motion. Ground following, external collisions, multiplayer ownership and world persistence are decisions for the host game.

## Rebuild or change it

The recipe archive includes a validated design.json, drawings, manifest, Install.lua and a Montage folder with the source files and three sound samples. MF Recipe contains brush data and pivots. MF Build commits native operations and saves. MF Use, Motion, Rig and Sound provide behavior. MF Player is the replaceable example operator.

To change the design, import an edited copy of design.json into MatterFactory as a new edition. Do not directly alter an archived run. The operator validates and compiles the JSON on import. Untrusted executable Lua is never accepted as a recipe.

For manual testing, use a fresh, empty 128 voxels/metre starter with the Touch Kit. Import the recipe's Montage folder and wait for the scripts and audio to index. Supply the actual asset UIDs to Install.lua in a local `MatterFactoryAssetUIDs` table with the roles listed in that script. Studio's .zma sidecars hold the assigned IDs. The automated bake records them in asset-uids.json. Execute Install.lua once on the server. Poll the root's MF Build:status(). Only after state is "ready" call the build component's save("@@KEY@@") once. Wait for save and reload, inspect the parts and test the controls in a fresh guest. Installation is for the disposable test scene only.
