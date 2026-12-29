-- Prefab interface. One controller per instance. The host game decides who can use it.
-- Coordinates are in the parent's unscaled local frame. No camera or input takeover.
local self={}
function self:Attach()
    self.component.syncToClients=true
    self.net=util:makeNetworkedTable(self,{state=false})
    self.elapsed=0
end

function self:bind()
    if self.ready then return true end
    local recipe=self.obj:FindScript("MF Recipe")
    if not recipe then return false end
    if self.onServer then
        local baker=self.obj:FindScript("MF Build")
        if baker and baker.state~="idle" and baker.state~="ready" then return false end
    end
    self.spec=recipe:manifest()
    self.motion=self.obj:FindScript("MF Motion")
    self.use=self.obj:FindScript("MF Use")
    self.sound=self.obj:FindScript("MF Sound")
    if not (self.motion and self.use and self.sound) then return false end
    self.bodies={}
    for _,p in ipairs(self.spec.parts) do
        local o=self.obj:GetChild(self.spec.key.." "..(p.id:gsub("_"," ")))
        if not o then return false end
        self.bodies[p.id]=o
    end
    if self.onServer then self.use:begin(self.spec) end
    self.ready=true
    return true
end

-- Pass the actual player's local XZ while on foot so range checks apply.
function self:interact(name,down,x,z)
    if not self.onServer or not self:bind() then return false end
    local s=self.use.s
    if not s.mounted and x and z then s.px,s.pz=x,z end
    return self.use:button(name,down)
end

function self:drive(dt,throttle,steering,heading,boundary)
    if not self.onServer or not self:bind() then return end
    local s=self.use:step(dt,throttle,steering,heading or 0,boundary)
    self.motion:apply(s,self.bodies,self.spec.parts)
    self.elapsed=self.elapsed+dt
    if self.elapsed>=.034 or not self.net.state then
        local packet={}
        for k,v in pairs(s) do packet[k]=v end
        packet.base=self.obj.pos
        packet.rotation=self.obj.rot
        packet.scale=self.obj.scale
        self.net.state=packet
        self.elapsed=0
    end
    return s
end

function self:Update(dt)
    if self.onServer or not self.net.state or not self:bind() then return end
    local snap=self.net.state
    self.obj.receiveTransform=false
    self.obj.pos,self.obj.rot,self.obj.scale=snap.base,snap.rotation,snap.scale
    if not self.view then self.view={} end
    local f=math.min(1,dt*22)
    for k,target in pairs(snap) do
        local value=self.view[k]
        if type(target)=="number" and value and snap.age>=(self.lastAge or 0) and
           (k=="x" or k=="z" or k=="yaw" or k=="steer" or k=="travelled" or k=="spin" or k=="amount") then
            self.view[k]=value+(target-value)*f
        else self.view[k]=target end
    end
    self.lastAge=snap.age
    for _,o in pairs(self.bodies) do o.receiveTransform=false end
    self.motion:apply(self.view,self.bodies,self.spec.parts)
    self.sound:mix(snap)
end
return self
