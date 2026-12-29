# MatterFactory recipe 1

Use one JSON object. No Markdown fences, comments, code or extra properties. All coordinates are metres in the same asset rest frame. The floor is y=0. Up is +Y, forward travel +X, and the principal viewer is on +Z, slightly above and toward +X. Centre the footprint on the origin. A generous hand-sized prop can be 0.6 to 1.2 metres wide for the test player.

Use these eight required fields. An optional ninth field can be `alignment` for a single shaft challenge, `sorter` for three independent wheels, `sight` for a two-axis telescope, `cart` for a walking operator or `footrests` for a seated driver.

- `schema` must be `"matterfactory/1"`.
- `name` is a short original label, up to 54 printable characters. `story` is a plain one-line player instruction up to 320 characters. Say what can actually be done.
- `mode` is `toggle` for starting and stopping, `latch` for opening and closing, `spring` for holding and releasing, `index` for a four-position selector or an optical sight, or `ride` for a mountable vehicle.
- `cue` is one of `bell`, `chirp`, `clack`, `horn`, `hiss`, `chime`. J or the labelled touch button plays it, except in the three-wheel puzzle where the release plays it automatically. For a cart, opening and closing the display triggers the cue. A click and a motor or freewheel are supplied for use and sustained movement.
- `rate` is 0.1 to 10. For toggles this is rotations per second, for spring and latch the fraction of travel per second, for ride the top speed in m/s. For index use 0.5 to 2 steps per second.
- `seat` is [0,0,0] except on a ride, where it is the rider’s hip position. A handcart uses the standing hip described below. Match the demonstration rider near [-0.23,0.99,0], pedals at [-0.095,0.318,0] and grips at [0.30,1.08,±0.21]. Use vehicle wheels with a Z axle and X travel.
- `parts` is an array of 2 to 18 objects. Use at least one fixed and one clearly moving part. Each part has four required fields and up to two optional fields.

A part has `id` (unique short lowercase identifier, starts with a letter, digits and underscores allowed, up to 23 characters), `pivot` ([x,y,z]), `drive` and `brushes`. Keep the case, lid, crank, wheels or other articulated parts physically separate. Every pivot and brush uses the same rest coordinates. The baker subtracts the pivot for you.

For a joint on a moving carrier, an optional fifth field `"parent":"wheel"` gives the id of an earlier moving part. A child needs its own moving drive. Put rigid attachments in the same part instead. Keep every pivot and brush in the common rest frame. The child moves about its own pivot first, then inherits the carrier's transform, recursively. For instance, a spinning turntable can carry a horse driven vertically by `["stroke","y",0.15]`. An axle spinning at −1 on a wheel spinning at +1 around parallel axes stays upright while it goes around. Check the complete path, especially transitions and other pieces on the same carrier.

## Motion

For a latch, spring, cart, sorter or sight, a swing or slide can include an optional `"window":[start,finish]`. Fractions use the entire opening stroke, with 0 fully shut and 1 fully open. Cover at least 0.1 of the stroke. A joint waits until start, eases over the interval with the cubic 3t² − 2t³, then holds. It follows the same path in reverse on closing. Omit the field for normal linear travel. Give a connected linkage matching windows. Sequence locks, doors and contents with separate intervals to leave moving parts room. A child always follows its moving parent, even outside the child's own interval.

For toggle followers only, an optional numeric `"phase"` field from −360 to 360 offsets the common crank angle by that many degrees. With offset φ, rock and reciprocate multiply their amplitude by sin(θ + φ) − sin(φ). Sweep and stroke use [cos(φ) − cos(θ + φ)] / 2. Build each follower at the correct starting offset for θ = 0. For a three-throw crank use 0, 120 and −120 degrees. A part can have both a parent and a phase.

Except for an optical sight, each index press turns the shaft by a quarter turn, then stops at that selection. Use an odd integer spin ratio for the main selector. Other spinning parts may have any nonzero integer ratio from −12 to 12. Slide and swing follow a four-lobed cam, reaching full travel halfway through each step before returning to rest. Fixed and pulse also work. Choose four distinct stations and show how to step through them.

A drive is [source, axis, amount]. Axis is x, y or z. These are right-handed rotations. Positive rotation about Z takes +X to +Y. Use ["fixed","z",0] for the body. Continuous "spin" uses signed speed ratio, up to 12 in magnitude. "wave" oscillates by the given angle in degrees at the common rate. Use "swing" for a door or lid that moves to an angle in degrees, "slide" for 0.01 to 1.5 metres of signed linear travel, and "pulse" to kick a striker in degrees on a sound cue. A toggle needs visible motion while on. A spring or latch should have a swing or slide. For a ride supply two or more ["roll","z",radius] wheels with radius 0.08 to 1.2 m, front wheel centred at positive X. "steer" uses degrees and "crank" uses a speed ratio. Keep clearance throughout the arc. Check which direction a hinge opens.

For toggles the shared phase θ starts at zero and advances at 2π × rate × power radians per second. Power ramps between 0 and 1. "spin" turns by θ times its speed ratio. "wave" turns by sin(θ) × power × its angle, returning to rest after switch-off. "slide" follows power once. For a mechanical linkage use ["reciprocate","y",0.08] for a signed offset of 0.08 × sin(θ) metres or ["stroke","x",0.16] for a one-sided offset of 0.16 × (1 − cos(θ)) / 2 metres. For a rocker arm use ["rock","z",15] for an angle of 15 × sin(θ) degrees or ["sweep","z",24] for 24 × (1 − cos(θ)) / 2 degrees. These four cyclic drives are toggle only. They freeze in phase with the crank at any stop. The axis and sign are yours to choose. Leave travel clear in both directions.

On a pedal ride each rolling wheel whose pivot has positive X also steers up to 24 degrees about its own Y axis. Give the steering fork the same pivot and ["steer","y",24]. The rider's right pedal starts at [0.022,0.424,0.154], the left at [-0.212,0.212,-0.154]. Use a shared crank pivot of [-0.095,0.318,0] and ["crank","z",1]. Allow vertical entry clearance over the seat for the rider's jump.

For a vehicle with fixed footrests, use `"footrests":["body",14,17]` with the fixed part ID and the one-based brush numbers of the left and right pads. Give the rider a steering assembly and two level, exposed solid boxes at least 0.225 m long by 0.105 m wide. Centre them near [0.157,0.405,±0.148] with a thickness of 0.039 m. Negative Z is the driver's left. Keep the top surface clear under each sole. The wheels still turn as you travel and the driver keeps both feet on the pads.

## Physical construction

Brushes combine in listed order within their own part. Start with a solid. Use 1 to 200 brushes per part and at most 384 across the asset. Coordinates must stay within ±3 m. Keep bounding box volumes of all brushes below 8 cubic metres in total. Work at 128 voxels per metre. Make every feature at least two voxels thick, ideally 0.025 m or more.

- ["box", material, hex, x, y, z, width, height, depth] uses a centre and full extents.
- ["rod", material, hex, x1, y1, z1, x2, y2, z2, radius] makes a flat-ended cylinder.
- ["bar", material, hex, x1, y1, z1, x2, y2, z2, radius] makes a round-ended capsule.
- ["ball", material, hex, x, y, z, radius] makes a sphere.

Use six RGB hex digits without a hash. Materials are paint, wood, leather, fabric, rubber, ceramic, plastic, mortar, brick, soil, vegetation, fruit, food, snow, ice, steel, bronze, copper, gold, aluminium, nickel and chromium. Metals have their own reflections. Also available are bedrock (rock), stone (cracked cobble), sand (beige grain) and concrete (grey form-board). These four native textures replace the colour in Studio. Pick representative RGB for the drawings. Use "cut" as a material with "000000" to remove the volume of that brush from that part. Make cuts before adding internal details. There are no external scripts, imports, images or machines. Drive geometry and behavior with these fields only.

Build hollow structures with genuine cavities and an interior worth seeing in section. Prefer a structural material for every solid, including things inside a housing. A coloured steel tube is steel. Use paint only as a coating. Bore sockets and bearings before inserting the moving part. Give each separate load-bearing piece a connection to its own assembly. Check clearances at intermediate positions, including full steering lock and a moving pedal.

## Optional alignment challenge

Only for a scored `toggle` or `index`, you may add `"alignment":{"tolerance":18,"marks":[["outer",22,"y"],["inner",23,"y"]]}`. Give one to eight distinct markers. Each entry names an independently spinning part without a parent, the one-based index of a visible solid brush in its ordered list, and a target direction (`x`, `-x`, `y`, `-y`, `z` or `-z`) perpendicular to the axle. Use nonzero integer spin ratios. The brush centre must survive all later operations and sit at least 25 mm off the axis. Give the player a fixed, visible target and clear instructions. Judge the marker centres, including the midpoint between endpoints for a rod or bar.

Every marker must stop within the given half-angle in degrees (1–45). Start outside the target. An index must have a winning detent. A toggle must allow at least 0.1 seconds to stop in each outcome, including a miss. Account for coasting. A successful stop plays the cue. Reset clears attempts and wins.

Save valid UTF-8 below 120,000 bytes. Compact JSON is fine. Run the supplied preview again after the last edit and check both images.

## Three independent wheel puzzle

Use `mode` set to `index` and include `"sorter":[18,18,18]` for this option. Give the three left-to-right dials a `"dial"` value of 1, 2 and 3. Each is a separate root part with `"drive":["spin","z",1]`. The three numbers in `sorter` are one-based indices of the marker brushes, in dial order. A marker centre must survive all later edits and start on the left, right or bottom of its wheel. Each wheel turns independently. A fourth, unparented part has `"dial":0` and slides along X. Place its pivot under the first wheel and use the exact distance between first and last wheel centres as its slide travel. Space wheels equally.

The player uses Turn or E for a quarter turn and Dial or J to select another wheel. Both are ignored while the wheel turns. When all three markers point up, a separate release stroke goes from zero to one in about 1.85 seconds. All remaining parts must be fixed, slide or swing. These slides and swings may have travel windows or inherit an earlier release joint. Keep release parts independent of the dials. Make a reward with actual volume and a clear reveal. The signal sounds partway through the release. Reset returns the dials and closes the mechanism. Give the touch player a clear visible target and include both controls in the story.

## Three-wheel handcart

For a handcart set `mode` to `ride`, `rate` to 0.6–2.4 m/s and `seat` to a standing hip position such as [-1.09,0.852,0]. Choose the hip X between −1.48 and −0.82. The player takes the bar from behind with Push or E, walks forward or backward and steers, stops with Brake or Space and releases with Push or E. When stopped, Display or J opens the case or closes it again. The wheels lock until it closes. Describe the actions in your story.

Make the first part fixed. Set the top-level `cart` integer to the one-based index of a solid horizontal rod or bar in this part. It must run along Z through both grips at ±0.212 m, extending to at least ±0.27 m. Its radius is 0.019–0.049 m. Locate it 0.37–0.506 m ahead of the hip at Y between 0.94 and 1.125 m. Keep the centre solid. Leave space behind the handle for the operator's legs, hands and torso. The grip approach starts at X = −1.44 and Z = 1.55.

Use three independent `roll` parts on Z axles with Y equal to their rolling radius. Centre the two equal rear wheels at X = 0 on opposite sides at matching |Z| of at least 0.204 m. Centre one swivelling wheel on Z = 0 and X from 0.38 to 1.36 m. Use exactly one separate steering fork with the same X and Z as that wheel and drive ["steer","y",24]. Wheel travel follows the actual turn, including unequal rear hub angles. Build the parked display from at least one swing or slide, optionally with windows and earlier swing or slide parents. These are the only supported moving parts. Allow room in every pose for the handle, walking operator, wheel rotation and fork steering. No saddle or pedals are needed.

## Two-axis survey

For an optical sight use `mode` set to `index`. Instead of a four-position shaft, provide `"sight":{"pan":"yoke","tube":"barrel","stars":[["chart",9],["chart",14],["chart",21]]}`. Assign part IDs and one-based brush numbers from your design. The independent yoke must drive `["swing","y",-48]`. Its child barrel shares its pivot and drives `["swing","x",36]`. Neither axis uses a window. Other moving parts must swing or slide as a reward. They can use windows and parent to each other. Keep these separate from the optical assembly.

Build a hollow barrel pointing down local −Z at rest. Leave a straight passage through the whole assembly, at least 19 mm in radius. Surround it with continuous walls at 120 and 240 mm forward of the shared pivot. The inner radius there must be 19–180 mm. Leave the view clear for 500 mm behind that pivot.

Use three visible solid coloured balls with radii from 50 to 120 mm on fixed parts. Place their centres 0.8–2.4 m from the pivot, along three distinct reachable bearings. Pan sweeps −48 to 48 degrees in 24 degree steps. Tilt runs from level to 36 degrees in 18 degree steps. Each reverses at its limits. For pan A and elevation E, the direction vector is [sin(A) cos(E), sin(E), −cos(A) cos(E)]. Keep positions accurate to five decimals in metres. Leave straight ahead at level empty. Require at least two elevations and at least one off-centre target. Test the actual lines of sight through the barrel to the target faces. Do not cover their centres with later brushes.

Use Pan or E and Tilt or J to advance a single stop. View or O cycles through the scope and the overview. The controller sounds the chosen cue at each new target and releases the reward on the third distinct sighting. Reset clears the survey.
