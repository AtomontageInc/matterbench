local ob = assert(Scene:GetObjectByName("MatterBench ring probe"))
local vd = assert(ob:GetComponentByType("VoxelData"))
local center, size = vd.data:GetPreciseLocalBounds()
local function xyz(p) return {p.x,p.y,p.z} end
local samples = {}
-- Top-down checks centered on the axis and through each side of the rim.
for i,offset in ipairs({{0,0},{.1875,0},{-.1875,0},{0,.1875},{0,-.1875}}) do
    local from = Vec3(offset[1],20.5,offset[2])
    local h = Cast:Ray(from,Vec3(0,-1,0)):Force(ob):Run()
    samples[i]={from=xyz(from),hit=h and xyz(h.pos) or false}
end
local result = {
    pending=Vox:pendingEdits(), mesh_count=#ob:GetComponentsByType("Mesh"),
    occupied=vd.data.hasAnyVoxels, editable=vd.data.isEditable and vd.editable,
    density=1/(vd.data.voxelSize*ob.scale), origin=xyz(ob.pos),
    center=xyz(center), size=xyz(size), samples=samples
}
return "NATIVE_START" .. json.stringify(result) .. "NATIVE_END"
