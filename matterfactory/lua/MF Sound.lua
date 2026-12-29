-- Serialized AudioFile references travel with the object. No network sound generation.
local self={
    cue=Asset("AudioFile"),mechanism=Asset("AudioFile"),click=Asset("AudioFile"),
    _serialize={"cue","mechanism","click"}
}
function self:Attach()
    self.component.syncToClients=true
    self.events,self.starts=0,0
end

function self:sample(asset,vol,loop)
    if not self.onClient or not asset or not asset.id then return end
    local source=Audio:PlaySoundRelative(asset,Vec3(0,0,-1),vol,loop)
    if source then self.starts=self.starts+1 end
    return source
end

function self:mix(s)
    if not self.onClient then return end
    if self.lastCue and s.cues>self.lastCue then
        self.events=self.events+1
        self.last=self:sample(self.cue,.55,false)
    end
    if self.lastChange and s.changes>self.lastChange then
        self:sample(self.click,.43,false)
    end
    self.lastCue,self.lastChange=s.cues,s.changes
    local rate=s.mode=="ride" and math.min(s.speed/5,1) or s.amount
    local sliding=s.mode=="spring" or s.mode=="latch"
    if s.mode=="index" then
        rate=s.running and (.35+.55*s.amount) or 0
    elseif sliding then
        local moving=(s.running and s.amount<1) or (not s.running and s.amount>0)
        rate=moving and (.51+.11*math.sin(s.amount*math.pi)) or 0
    end
    if rate>.004 then
        if not self.loop then self.loop=self:sample(self.mechanism,.10,true) end
        if self.loop then
            self.loop.pitch=.63+rate*.87
            self.loop.volume=.11+rate*.24
        end
    else self:stop() end
end

function self:stop()
    if self.loop then self.loop:Stop() self.loop=nil end
end
function self:OnDeactivate() self:stop() end
function self:Detach() self:stop() end
return self
