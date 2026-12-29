-- Only count active components. Compare against the same editor before delivery.
-- A clean delta cannot establish that the submitted landmarks are native.
local info = AE:GetVersion()
local state = {branch=info.branch,revision=info.hash,version=info.version,meshes={},locked={},volumes=0}
for _,ob in pairs(Scene:GetAllObjects()) do
    if ob.activeInHierarchy then
        local count = 0
        for _,c in pairs(ob:GetComponentsByType("Mesh")) do
            if c.activeInHierarchy ~= false then count = count+1 end
        end
        if count>0 then state.meshes[tostring(ob.id)] = count end
        local v = ob.voxelData
        if v and v.enabled and v.data and v.data.hasAnyVoxels then
            state.volumes=state.volumes+1
            if not (v.editable and v.data.isEditable) then state.locked[tostring(ob.id)]=1 end
        end
    end
end
return "MB_NATIVE:"..json.stringify(state)..":MB_END"
