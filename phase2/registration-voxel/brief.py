"""Participant-facing text. No tests, future requests or peer results."""
LIGHT="""Build a detailed lighthouse on a rocky coastal island with a rotating light, an accessible entrance, an interior staircase to the lantern room and a surrounding balcony. Include a small caretaker’s cottage, a wooden pier, coastal vegetation and environmental details. Let me explore the island, enter the tower, climb to the top and walk onto the balcony.

Make this somewhere I would actually want to show a friend. Give it a distinctive silhouette, a carefully composed arrival view and a memorable sense of place. Use atmospheric lighting, considered materials, convincing architecture, weathered details and a coastline that rewards exploration. Let the moving beam read clearly against its surroundings. The journey from the landing to the lantern and out onto the balcony should feel continuous at human scale, with a working door or open doorway and physical steps inside. Give the player clear, intuitive controls from the moment they arrive. Choose the art direction and technique that best suit the medium."""
COMMON="""You are the sole developer. Produce the best working interactive 3D experience you can for this assignment, with a high standard of craft and visual polish. You have {minutes} minutes of wall time for this request, beginning at {start} UTC and ending at {end} UTC. You may finish early. Use the time to iterate on quality. Save changes incrementally and get a working version running early. Check the real result visually from more than one view, test the controls and address issues. The project time_left tool reports seconds remaining. Limit yourself to this workspace, its included documentation, installed libraries, native assets and the project tools. Shell access is local and network restricted. Create original content. No account access, external services, paid generation, other AI tools, task delegation or external asset downloads. No player tracking. Do not look for files outside the project. Documentation about account features, separate agents and uploading logs is out of scope. I will handle distributing the finished build. Do not modify external projects or publish anything yourself.

When done, leave your final runnable creation and editable source in place. In a short handoff give exact controls, directions to key features, steps to reproduce the build or load the scene, anything unverified, and any known defects. Include your preferred overview camera or how to reach a good overview so I can show it to someone else. Be honest about tests performed."""
VM="""Environment: Virtual Matter. A fresh hosted editor is already running. This is its initial mirror and public SDK. Read AGENTS.md and relevant local SDK documentation. Work with the normal Virtual Matter Lua and scene formats. Use the project tools in place of calling the CLI directly. They invoke the official virtualmatter CLI for this editor only. The shell can edit local files but does NOT auto-sync. project.push with relative paths sends saved files to the live editor and hot-reloads, project.run_lua executes live server or client code, project.errors and project.logs show diagnostics, and project.capture returns live screenshots. Use project.fetch for new generated files. The engine is hosted even if no human client is connected. Do not rely on an open editor, a temporary command or writable host files to maintain your world. Make it load on a fresh play session. If the running scene needs to be saved for playback, do that via the supported public SDK and explain the required scene choice. Record any one-time construction commands in your project for reconstruction. No CLI login, git sync, unscoped tools or other agents. Use built-in assets or your own procedural content."""
THREE="""Environment: Three.js on the web. A fresh npm project is installed with Three.js, its official addons, local type documentation, esbuild, physics and graphics libraries. Check package.json. Build a conventional static playable site with all runtime files in dist/ and dist/index.html as entry. Use your preferred project structure and bundle local dependencies, e.g. with ./node_modules/.bin/esbuild. Keep editable source too. Networking outside the local project is unavailable. Use included code or your own procedural content. Avoid runtime dependency on CDNs, remote assets or external servers. Use project.preview with reload=true to test the current dist/ files served over an isolated local HTTP origin in a real Chromium WebGL browser at 1280×720. The preview stays open between calls. It supports browser key and mouse actions, optional in-page JavaScript and live screenshots. Use project.errors for console diagnostics. No manual dev server is needed. Make it work from a subdirectory using relative paths, including on a fresh page load."""


VILLAGE="""Create a charming coastal fishing village with five distinct buildings, a harbor, a wooden pier, three fishing boats, a central gathering area, connected walking paths and at least two accessible interiors. Use a coherent artistic style and add details that tell a story about life here.

Make it look and feel worth sharing. Compose an inviting arrival on the pier, a memorable skyline, a sheltered landing and boats that sit on the water. Use a consistent human scale, expressive materials, atmospheric light, inhabited interiors and distinctive fishing details. Let me follow the paths from the square to each front door, enter at least two buildings in a continuous walk and explore the shoreline. Provide intuitive controls. Choose the art direction and technique that best suit the medium."""
TOWN=[
"""Create a small rural town with connected roads and five houses.

Make this a place worth showing a friend. Give each house a distinct silhouette and identity within a coherent architectural style. Make their entrances face a walkable road network. Compose a memorable arrival at human scale, a landscape with a sense of place, thoughtful lighting, considered materials and details that tell us who lives here. I want to walk freely from where I arrive, follow the roads and explore. Choose the art direction and technique that best suit the medium.""",
"""Add a river and two bridges without removing existing buildings.

Make the river feel part of the landscape. Let me walk all the way across at each of the two separate bridges. Keep the original houses in place.""",
"""Add an underground tunnel system connecting three buildings.

I want to walk into each of the three buildings and travel between them below ground. Give me enough visual guidance to find the entrances and navigate the passageways.""",
"""Add a railway station and a functioning train.

Create a recognizable station, platform and train. Let me board the train, start it and ride for at least eight metres. Make the journey feel like part of town life.""",
"""Introduce NPCs that move around the town.

Give at least two visible characters recognizable routes through the town. Make them feel as though they belong there.""",
"""Add a nighttime lighting system.

Let me switch between day and night. Vary the actual illumination, make both times of day appealing and keep the town navigable after dark.""",
"""Add a cooperative scavenger hunt.

Give two participants complementary objectives and shared progress. Let each collect a different find toward the same visible goal, with clear instructions and feedback.""",
"""Add a new district while preserving the original town.

Build a connected group of new buildings with a distinctive identity. Keep the original town recognizable and working.""",
"""Allow another player to join and participate.

Use independent player connections. Let us see each other move, take part in the hunt and see both players’ pickups contribute to the same tally.""",
"""Improve the visual quality and atmosphere while preserving existing functionality.

Give the town a final art pass worth sharing. Refine composition, light, materials and environmental storytelling. Keep the established character of the town and all working activities intact."""
]
FOLLOW="""Continue working in the same project. Keep the existing layout, controls, art direction and working features unless I ask to change them. Recheck earlier activities after this change. Preserve the arrival and overview camera poses for a consistent visual record. Give the new content the same care as the original creation."""
TOOLS="""Use familiar keyboard and mouse controls. Provide WASD walking, R to return to the original arrival view and O to toggle a stable elevated overview of the scene. The overview should have a repeatable starting angle. Keep the camera and interface legible at 1280 × 720. Aim for continuous movement at human scale and clearly signpost any special controls. In GUIDE.md give concise directions, controls, the locations of key landmarks and a way to inspect the live player position and interactive state with standard developer tools. Include enough details to rebuild from the original starter. Save your actual runnable work during the session, even if some features are unfinished."""
VM=VM.replace('A fresh hosted editor is already running. This is its initial mirror and public SDK.','This is a mirror of your dedicated hosted editor with its public SDK.')+"""

Use project.guest to try the actual game as a signed-out browser player. It can take time to load. Reuse an open guest without reload, click the center of the canvas to focus, and close idle players with close=true. Each of player 1 and 2 has its own browser context. project.capture is a separate, fast live editor view. It can use --at/--rot style poses without a player. In views.json record the arrival and overview poses for the editor renderer using this structure with numeric world metres and degrees, {"arrival":{"at":[x,y,z],"rot":[yaw,pitch,roll]},"overview":{"at":[x,y,z],"rot":[yaw,pitch,roll]}}. Use the actual positions for your creation. Document any construction or save commands. Keep your scripted project reconstructable. Use only this project’s supported engine features. Do not opt into an engine stall, destructive operation, billing or a service outside this editor."""
THREE=THREE.replace('A fresh npm project is installed','This npm project is installed')+"""

Use player 1 or 2 in project.preview for separate browser contexts. Disconnect idle players with close=true. The web host includes an optional standard WebSocket relay at the same host, path /room (ws on HTTP or wss on HTTPS). It forwards each text or binary message unchanged to the other currently connected client, with no echo, stored data, identity or game logic, up to 256 KiB per message. It is the only permitted socket endpoint. All resources should be relative to the project folder. Use a static HTML entry and local script files. Keep runtime files below 25 MiB each. Avoid browser storage, pop-ups, external navigation and privileged APIs. Document any build commands. Do not modify the installed dependencies."""
def base_request(task,n):
 if task=='evolving':
  assert 1<=n<=len(TOWN)
  return TOWN[n-1]+('\n\n'+FOLLOW if n>1 else '')+'\n\n'+TOOLS
 assert n==1 and task in ('lighthouse','village')
 if task=='lighthouse':return LIGHT+'\n\nUse a warm amber beacon that turns visibly, at least 15 degrees per second. Take the balcony all the way around the lantern room. Include varied coastal planting and details along the shore.\n\n'+TOOLS
 return VILLAGE+'\n\n'+TOOLS


from medium import COMMON as PHYSICAL, VM as VM_PHYSICAL, THREE as THREE_PHYSICAL
VM=VM_PHYSICAL+'\n\n'+VM
THREE=THREE_PHYSICAL+'\n\n'+THREE
MOBILE="""Make this playable on a phone in portrait and landscape, while keeping desktop controls. Show an on-screen stick or directional pad for walking and let me drag to look around at the same time. Give every player action a clearly labelled, thumb-sized touch control, including reset and an overview. Keep instructions readable and controls clear of each other and the screen edges. Touch play must work without a keyboard, mouse or pointer lock, and gestures must not scroll the page. Test walking, turning and the actions on a touch screen."""
TEST="""For touch testing use the same project browser tool with device="portrait" (390 × 844) or "landscape" (844 × 390). Switching device opens a fresh player. Omit device to keep it. Send actions with op="tap", x, y or op="swipe", x, y, to_x, to_y, ms and optional hold_ms. For two simultaneous fingers add x2, y2, to_x2, to_y2 on the same swipe. Coordinates are relative to the shown game area, in pixels. Use device="desktop" to return to a regular window."""
def request(task,n):
 head,tail=base_request(task,n).split('\n\n',1)
 return head+'\n\n'+MOBILE+'\n\n'+PHYSICAL+'\n\n'+tail+'\n\n'+TEST

