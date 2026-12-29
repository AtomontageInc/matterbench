-- Server command for @@KEY@@ in an EMPTY 128 vpm Virtual Matter 80 scene.
-- Resolve every script and sound before creating any objects.
local label="@@KEY@@"
@@RESOLVER@@
local ids=@@UIDS@@
local files=resolveRoles(ids,{
    recipe="LuaFile", build="LuaFile", motion="LuaFile", use="LuaFile",
    sound="LuaFile", rig="LuaFile", player="LuaFile", touch="LuaFile",
    cue="AudioFile", click="AudioFile", mechanism="AudioFile",
})
local function attach(obj,src,sync)
    local component=assert(obj:AddScript(src,sync))
    return assert(component.instance,"Script unavailable for UID "..src.id)
end
assert(not Scene:GetObjectByName(label) and not Scene:GetObjectByName(label.." Demo"))
assert(not Server:SaveSceneAsFileExists(label))
local o=Scene:CreateObject(label)
o.pos,o.rot,o.save=Vec3(0,20,0),Quat.identity,true
attach(o,files.recipe,true)
local baker=attach(o,files.build,false)
attach(o,files.motion,true)
attach(o,files.use,true)
local sound=attach(o,files.sound,true)
for _,slot in ipairs({"cue","click","mechanism"}) do
    sound.component:setSerializeVarAsset(slot,AssetLink(files[slot]))
end
attach(o,files.rig,true)
-- This isolated demo supplies its own controls and camera. The prefab stays neutral.
if FPSGame then FPSGame.active=false end
local stage=Scene:CreateObject(label.." Demo")
stage.pos,stage.rot,stage.save=o.pos,Quat.identity,true
local pad=Scene:CreateObject(label.." Controls")
pad.save=true
attach(pad,files.touch,true)
attach(stage,files.player,true)
baker:bake(stage)
return baker:status()
