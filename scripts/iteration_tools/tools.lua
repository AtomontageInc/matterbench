-- Run this same expression on the server in a fresh local Virtual Matter Studio.
-- Calls only the five constructors. All other checks are method lookups.
local origin = Vec3(0,20,0)
local tip = origin + Vec3(0,0.125,0)
local results = {}
local function constructor(name, make)
    local ok, value = pcall(make)
    results[name] = (ok and value ~= nil) and "constructed" or "error"
end
constructor("Box", function() return Box(origin, Vec3(.25,.25,.25)) end)
constructor("Sphere", function() return Sphere(origin, .125) end)
constructor("Capsule", function() return Capsule(origin, tip, .125) end)
constructor("Cylinder", function() return Cylinder(origin, tip, .125) end)
constructor("Polyhedron", function() return Polyhedron() end)
local function look(prefix, group, list)
    for name in string.gmatch(list, "%S+") do
        local ok, value = pcall(function() return group and group[name] end)
        results[prefix..":"..name] = not ok and "error" or value == nil and "absent" or type(value)
    end
end
look("Vox", Vox, "Add Copy Deflate Inflate Paint Remove SharpNormals SmoothNormals Smoothen Subtract flushEdits pendingEdits")
look("Shape", Shape, "Arc Extrude Heightfield Intersect Revolve SmoothIntersect SmoothSubtract SmoothUnion Subtract Torus Union")
look("Shape", Sphere(origin, .125), "Clip Color Cut Displace Elongate Material Metallicity Mirror Move Rotate Roughness Round Scale Shell Taper Texture TriplanarTexture Twist")
look("Noise", Noise and Noise.perlin, "Get Grid Fill")
return "NATIVE_START" .. json.stringify(results) .. "NATIVE_END"
