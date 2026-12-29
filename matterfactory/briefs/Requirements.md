Make this playable on a phone in portrait and landscape, while keeping desktop controls. Show an on-screen stick or directional pad for walking and let me drag to look around at the same time. Give every player action a clearly labelled, thumb-sized touch control, including reset and an overview. Keep instructions readable and controls clear of each other and the screen edges. Touch play must work without a keyboard, mouse or pointer lock, and gestures must not scroll the page. Test walking, turning and the actions on a touch screen.

Build the physical world in the native medium specified for your environment. Keep the terrain, buildings, interiors, props and moving objects editable in that medium. Use genuine spatial geometry wherever I can walk, enter or interact.

Required construction medium for Virtual Matter

Build the actual world with the native Vox API and editable voxel data. Read the supplied Skills/voxel-editing.md and relevant terrain guidance. Use server-side Vox operations with primitives such as Box, Cylinder, Sphere and Capsule. You may combine additions, cuts and painting, work on the static terrain and use VoxelData objects with transforms for individual, moving or reusable parts. Use only native voxel geometry for the terrain, buildings, walls, roofs, floors, stairs, plants, props, solid characters and vehicles, including every later addition. Preserve editable world data or the procedural source needed to reconstruct it in a fresh scene.

Do not construct or draw the physical world with Mesh components, triangles, polygon models, a custom renderer, sprites, impostors, a voxel-looking shader or a voxelizer import. A voxel foundation beneath mesh buildings does not meet this assignment. Ordinary interface text, controls, lighting, atmosphere, non-solid water effects and transient effects may use their normal APIs. These exceptions cannot stand in for physical scenery or game objects. This constraint applies on every request.

Test the actual voxel result after edits settle and check it in a fresh guest. Include the construction entry point, landmark coordinates in engine world space and any non-voxel effects in your handoff.
