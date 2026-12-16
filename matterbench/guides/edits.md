Edit a persistent 3D scene. Return a JSON array of 1–12 commands for the current request. Each command is an array. The scene starts empty with spawn [0,0,0], daylight, water at -0.795 and no walking surface or interactions. The kit supplies rendering, camera and the behaviors selected below.

Use these signatures, replacing parameters with numbers or quoted names. Work in metres. X and Z specify the footprint center. Colors are red, amber, pine, moss, blue, teal, sand, ivory, slate, timber or black.

- ["spawn",x,y,z] places the player's feet.
- ["floor",x,topY,z,width,depth,color] makes a walkable level surface. Cover the spawn and routes. Steps up or down must be at most 0.30 m high. ["water",x,topY,z,width,depth,color] blocks walking at its surface.
- ["box",x,baseY,z,width,height,depth,color] adds decoration. Same arguments for wall (solid), roof (gable), post (cylinder), rock, glass and train (a moving car part relative to the rail origin).
- ["beam",x,y,z,length] adds a horizontal sweeping amber beam. ["enable","toggle"] allows E to switch the lights.
- ["lamp",x,y,z], ["npc",x,y,z], ["pad",x,y,z], ["gold",x,y,z] and ["hatch",x,y,z] take floor height Y. NPCs patrol on X. F links two vertically aligned hatches. ["enable","night"] allows N to change lighting. ["enable","cooperative"] unlocks shared pickups when two players occupy separate pads. Place exactly two pads.
- ["rail",startX,y,z,endX] installs a route. E near a train part boards, departs and exits in turn.
- ["palette","dusk"] selects dusk, tropical or day. ["remove",i] deletes one zero-based part from the current list. Removing an absent part rejects the entire batch.

Each geometry command appends one part. Previous parts remain until removed. The current source shows center Y values and full dimensions. Retain the previous project. Leave at least one geometric part. Return just your commands, for example [["wall",7,0,4,3,2,0.2,"ivory"],["lamp",7,2,4]].
