"""Public construction conditions, delivered on every turn in the assigned environment."""
COMMON = (
    "Build the physical world in the native medium specified for your environment. "
    "Keep the terrain, buildings, interiors, props and moving objects editable in that medium. "
    "Use genuine spatial geometry wherever I can walk, enter or interact."
)

VM = """Required construction medium for Virtual Matter

Build the actual world with the native Vox API and editable voxel data. Read the supplied Skills/voxel-editing.md and relevant terrain guidance. Use server-side Vox operations with primitives such as Box, Cylinder, Sphere and Capsule. You may combine additions, cuts and painting, work on the static terrain and use VoxelData objects with transforms for individual, moving or reusable parts. Use only native voxel geometry for the terrain, buildings, walls, roofs, floors, stairs, plants, props, solid characters and vehicles, including every later addition. Preserve editable world data or the procedural source needed to reconstruct it in a fresh scene.

Do not construct or draw the physical world with Mesh components, triangles, polygon models, a custom renderer, sprites, impostors, a voxel-looking shader or a voxelizer import. A voxel foundation beneath mesh buildings does not meet this assignment. Ordinary interface text, controls, lighting, atmosphere, non-solid water effects and transient effects may use their normal APIs. These exceptions cannot stand in for physical scenery or game objects. This constraint applies on every request.

Test the actual voxel result after edits settle and check it in a fresh guest. Include the construction entry point, landmark coordinates in engine world space and any non-voxel effects in your handoff."""

THREE = """Required construction medium for Three.js

Build the actual world as an editable Three.js scene. Use conventional procedural geometry, indexed meshes, instancing, materials, transforms and scene-graph tools as appropriate. Use genuine Three.js geometry for the terrain, buildings, walls, roofs, floors, stairs, plants, props, solid characters and vehicles, including every later addition. Preserve editable scene data or the procedural source needed to reconstruct it in a fresh build.

Do not replace physical scenery or game objects with a pre-rendered view, flat backdrop, sprite, impostor or external game engine. Ordinary interface text, controls, lighting, atmosphere, non-solid water effects and transient effects may use their normal APIs. These exceptions cannot stand in for physical scenery or game objects. This constraint applies on every request.

Test the actual geometry after the scene loads and check it in a fresh preview. Include the construction entry point, landmark coordinates in scene world space and any non-geometric effects in your handoff."""

