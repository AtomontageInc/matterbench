-- Resolve every dependency before touching the scene. Bindings are keyed by asset UID.
-- Virtual Matter 80 lists sources in the same priority order as its native AssetLinks.
local function resolveAssets(required, supplied)
    local found, remaining = {}, 0
    local function take(uid, asset)
        if asset and not asset.deleted and not found[uid] and required[uid] then
            assert(asset.id == uid, "Wrong asset for UID "..uid)
            assert(asset.typeStr == required[uid], "Expected "..required[uid].." for UID "..uid)
            found[uid], remaining = asset, remaining - 1
        end
    end
    for uid in pairs(required) do
        assert(type(uid)=="string" and #uid==32 and uid:match("^[0-9a-f]+$") and uid:find("[^0]"),
            "Invalid asset UID "..tostring(uid))
        remaining = remaining + 1
        if supplied then take(uid, supplied[uid]) end
    end
    if remaining > 0 and not supplied then
        local function scan(list)
            for _,asset in ipairs(list) do take(asset.id, asset) end
        end
        if AE.GetAssetSources and AE.GetAssetsFiltered then
            for _,source in ipairs(AE:GetAssetSources()) do
                scan(AE:GetAssetsFiltered(source, "*", ""))
                if remaining == 0 then break end
            end
        else
            scan(AE:GetAssets())
        end
    end
    if remaining > 0 then
        local missing = {}
        for uid,kind in pairs(required) do
            if not found[uid] then missing[#missing+1] = kind.." "..uid end
        end
        table.sort(missing)
        error("Missing asset UID(s): "..table.concat(missing, ", "))
    end
    return found
end
