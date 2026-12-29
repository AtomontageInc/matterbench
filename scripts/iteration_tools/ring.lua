-- Hand-written fallback, identical on each version. One empty editable body.
local name = "MatterBench ring probe"
assert(not Scene:GetObjectByName(name))
local ob = Scene:CreateObject(name)
local p = Vec3(0,20,0)
ob.pos = p
ob:AddComponent("VoxelData").syncToClients = true
local edits = {}
if Shape and type(Shape.Torus) == "function" then
    Vox:Add(Shape.Torus(p, Quat.identity, .1875, .0625)):Force(ob):Run()
    edits[1] = "Add torus"
else
    Vox:Add(Cylinder(p-Vec3(0,.0625,0),p+Vec3(0,.0625,0),.25)):Force(ob):Run()
    Vox:Remove(Cylinder(p-Vec3(0,.125,0),p+Vec3(0,.125,0),.125)):Force(ob):Run()
    edits[1] = "Add cylinder"
    edits[2] = "Cut center"
end
return "NATIVE_START" .. json.stringify(edits) .. "NATIVE_END"
