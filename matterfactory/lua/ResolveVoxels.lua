-- Each files entry is a voxel asset UID. The hub is built procedurally.
function Kit:resolve(plan, supplied)
    local required = {}
    for _,part in ipairs(plan or self.parts) do
        for _,uid in ipairs(part.files) do
            if uid ~= "@hub" then required[uid] = "VoxelFile" end
        end
    end
    return resolveAssets(required, supplied)
end
