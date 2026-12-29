-- Optional marker challenge. Keep all scoring on the server. An attempt
-- ends only at rest, including any coast after the player releases the drive.
local reset,button,step=self.reset,self.button,self.step
function self:reset()
    reset(self)
    local s=self.s
    s.attempts,s.wins,s.verdict=0,0,0
    s.tracking=false
end
function self:button(name,down)
    local accepted=button(self,name,down)
    if accepted and name=="use" and down and self.s.running then self.s.verdict=0 end
    return accepted
end
function self:step(...)
    local old=self.s.spin
    local s=step(self,...)
    if s.spin~=old then s.tracking=true end
    if s.tracking and not s.running and s.amount==0 then
        local task=self.spec.alignment
        local win=true
        for _,marker in ipairs(task.targets) do
            local angle=marker.phase+marker.ratio*s.spin
            if math.cos(angle)<math.cos(task.limit) then win=false break end
        end
        s.tracking=false
        s.attempts=s.attempts+1
        s.verdict=win and 1 or -1
        if win then
            s.wins=s.wins+1
            s.cues=s.cues+1
            s.pulse=1
        end
    end
    return s
end
