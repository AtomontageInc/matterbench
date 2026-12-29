local function resolveRoles(ids, types)
    local need, files = {}, {}
    for role,kind in pairs(types) do
        local uid=assert(ids[role], "Missing UID for "..role)
        assert(not need[uid] or need[uid]==kind, "Conflicting asset type for UID "..uid)
        need[uid]=kind
    end
    local assets=resolveAssets(need)
    for role in pairs(types) do files[role]=assets[ids[role]] end
    return files
end
