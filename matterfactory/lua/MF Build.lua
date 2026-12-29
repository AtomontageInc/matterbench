-- Native, editable geometry only. Wait for every asynchronous write before saving.
local self={}
local function v(a) return Vec3(a[1],a[2],a[3]) end

function self:Attach()
    self.state="idle"
    self.done=0
end

function self:startPart(p)
    local parent=p.test and self.stage or self.obj
    local name=parent.name.." "..(p.id:gsub("_"," "))
    assert(not Scene:GetObjectByName(name),"Occupied object name "..name)
    local o=Scene:CreateObject(name)
    o.parent=parent
    o.save=true
    o.pos=self.origin+v(p.pivot)
    o.rot=Quat.identity
    local vd=o:AddComponent("VoxelData")
    vd.editable,vd.syncToClients,vd.save=true,true,true
    self.bodies[p.id]=o
    self.parts[#self.parts+1]=p
    for _,a in ipairs(p.brushes) do self.queue[#self.queue+1]={part=p,brush=a} end
end

function self:bake(stage)
    assert(self.onServer and self.state=="idle","Bake requires a new server object")
    local recipe=assert(self.obj:FindScript("MF Recipe"))
    self.origin=self.obj.pos
    self.queue,self.parts,self.bodies,self.refills={},{},{},{}
    self.state="constructing"
    self.stage=stage
    recipe:construct(self,stage~=nil)
    assert(#self.queue>0,"Empty bake")
    self.state="baking"
    -- Studio replaces a saved scene with empty static terrain on first reload.
    -- Put one native footing below the private demo pad. It is separate from the prefab.
    if stage then
        Vox:Add(Box(self.origin-Vec3(0,.41,0),Vec3(.64,.36,.64)))
            :Material("concrete"):ForceStatic():OnFinished(function(_,_,status)
                if status=="error" then
                    self.state,self.problem="failed","Test pad footing"
                else self:advance() end
            end):Run()
    else self:advance() end
end

function self:advance()
    local i=self.done+1
    local item=self.queue[i]
    if not item then self.state="committed" return end
    local a=item.brush
    local function point(j) return self.origin+Vec3(a[j],a[j+1],a[j+2]) end
    local shape
    if a[1]=="box" then shape=Box(point(4),Vec3(a[7],a[8],a[9]))
    elseif a[1]=="bar" then shape=Capsule(point(4),point(7),a[10])
    elseif a[1]=="rod" then shape=Cylinder(point(4),point(7),a[10])
    elseif a[1]=="ball" then shape=Sphere(point(4),a[7])
    else error("Unknown brush") end
    local body=self.bodies[item.part.id]
    local function color(j) return (tonumber(a[3]:sub(j,j+1),16)/255)^2.2 end
    local function fail(reason)
        self.state="failed"
        self.problem="Commit "..i.." in "..item.part.id.." / "..tostring(reason)
    end
    local function commit(stage)
        local remove=a[2]=="cut" or stage=="clear"
        local op,reason
        if remove then op=Vox:Remove(shape)
        else op=Vox:Add(shape):Material(a[2]):Color(color(1),color(3),color(5)) end
        op:Force(body):OnError(function(why) reason=tostring(why) end)
        :OnFinished(function(_,_,status)
            if self.state~="baking" or self.done~=i-1 then return fail("Out of order") end
            -- Studio 80 can reject a fully buried same-material inclusion with no
            -- writes. Clear that exact shape in this part and refill it once.
            -- Painting would leave the old core. Never mask a failed replacement.
            if status=="error" and not remove and stage=="initial" and reason
                and reason:find("completed without writing a single voxel",1,true) then
                self.refills[#self.refills+1]={index=i,part=item.part.id,reason=reason}
                return commit("clear")
            end
            if status~="success" and not (status=="noop" and a[2]=="cut") then
                return fail(reason or status)
            end
            if stage=="clear" then return commit("refill") end
            self.done=i
            self:advance()
        end):Run()
    end
    commit("initial")
end

function self:Update()
    if not self.onServer or self.state~="committed" then return end
    self.state="placing"
    for _,p in ipairs(self.parts) do
        local o=self.bodies[p.id]
        local data=o:GetComponentByType("VoxelData").data
        if not (data.hasAnyVoxels and data.volume>0 and data.isEditable) then
            self.state,self.problem="failed","Empty or locked part "..p.id
            return
        end
        o.scale=p.scale or 1
        o.pos=self.origin+v(p.pivot)
        assert(math.abs(data.voxelSize*128-1)<.001,"Use an empty 128 vpm scene")
    end
    self.state="ready"
end

function self:status()
    return {state=self.state,committed=self.done,operations=self.queue and #self.queue,
        problem=self.problem,refills=self.refills}
end

function self:save(label)
    assert(self.onServer and self.state=="ready","Wait for a complete bake")
    assert(not Server:SaveSceneAsFileExists(label),"Scene exists")
    local files={}
    for _,p in ipairs(self.parts) do
        local vd=self.bodies[p.id]:GetComponentByType("VoxelData")
        local path=label.." "..(p.id:gsub("_"," "))..".am"
        assert(not vd:SaveAsFileExists(path),"Existing part "..path)
        local asset=assert(vd:SaveAs(path,false),"Could not save "..path)
        files[p.id]=asset.relpath
    end
    local prefab=assert(Server:MakePrefab(self.obj),"Prefab save failed")
    files.prefab=prefab.relpath
    assert(Server:SaveSceneAs(label) and Server:SaveScene(),"Could not save scene")
    files.scene=Server:GetCurrentScene().relpath
    return files
end
return self
