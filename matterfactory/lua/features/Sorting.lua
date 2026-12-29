-- Optional three-wheel route puzzle. The visible arrows and the notches on the
-- same shafts must all face up before the shared rack can drop.
local dialKeys={"dial1","dial2","dial3"}
local reset,button,step=self.reset,self.button,self.step
function self:reset()
    reset(self)
    local s=self.s
    s.dial1,s.dial2,s.dial3=0,0,0
    s.selected,s.pointer,s.grant=1,0,0
    s.aligned,s.won=0,false
end

function self:button(name,down)
    local s=self.s
    if down and (name=="use" or name=="cue") then
        if s.won or s.running or not self:near() then return false end
        if name=="cue" then
            s.selected=s.selected%3+1
            s.changes=s.changes+1
            return true
        end
    end
    return button(self,name,down)
end

function self:step(dt,...)
    local before,active=self.s.spin,self.s.running
    local s=step(self,dt,...)
    dt=math.max(0,math.min(.1,dt))
    local id=dialKeys[s.selected]
    s[id]=s[id]+(s.spin-before)
    local goal=(s.selected-1)*.5
    s.pointer=s.pointer+math.max(-dt*3,math.min(dt*3,goal-s.pointer))
    if active and not s.running then
        local n=0
        for i,t in ipairs(self.spec.sorter.targets) do
            if math.cos(t.phase+s[dialKeys[i]])>.99999 then n=n+1 end
        end
        s.aligned=n
        if n==3 then s.won=true s.changes=s.changes+1 end
    elseif s.won and s.grant<1 then
        local old=s.grant
        s.grant=math.min(1,s.grant+dt*.54)
        if old<.57 and s.grant>=.57 then
            s.cues=s.cues+1
            s.pulse=1
        end
    end
    return s
end
