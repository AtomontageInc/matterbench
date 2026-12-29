-- Two independent detented gimbal axes. Only a settled sighting can score.
local reset,button,step=self.reset,self.button,self.step
local yaw={0,.5,1,.5,0,-.5,-1,-.5}
local elevation={0,.5,1,.5}
function self:reset()
    reset(self)
    local s=self.s
    s.az,s.el,s.azStop,s.elStop,s.aimAxis=0,0,1,1,0
    s.panBody,s.tubeBody=self.spec.sight.pan,self.spec.sight.tube
    s.stars,s.found,s.hit,s.grant,s.won=0,0,0,0,false
end

function self:button(name,down)
    if down and (name=="use" or name=="cue") then
        local s=self.s
        if s.won or s.running or not self:near() then return false end
        if not button(self,"use",true) then return false end
        s.aimAxis=name=="use" and 1 or 2
        if name=="cue" then button(self,"use",false) end
        s.hit=0
        return true
    end
    return button(self,name,down)
end

function self:step(dt,...)
    local active=self.s.running
    local s=step(self,dt,...)
    if active then
        local t=s.running and s.progress or 1
        local f=t*t*(3-2*t)
        local horizontal=s.aimAxis==1
        local stops=horizontal and yaw or elevation
        local position=horizontal and s.azStop or s.elStop
        local follow=position%#stops+1
        local value=stops[position]+(stops[follow]-stops[position])*f
        if horizontal then s.az=value else s.el=value end
        if not s.running then
            if horizontal then s.azStop=follow else s.elStop=follow end
            local a,e=math.rad(s.az*48),math.rad(s.el*36)
            local dx,dy,dz=math.sin(a)*math.cos(e),math.sin(e),-math.cos(a)*math.cos(e)
            for i,goal in ipairs(self.spec.sight.targets) do
                local v=goal.direction
                if dx*v[1]+dy*v[2]+dz*v[3]>.99999 then
                    s.hit=i
                    local bit=2^(i-1)
                    if math.floor(s.stars/bit)%2==0 then
                        s.stars=s.stars+bit
                        s.found=s.found+1
                        s.cues=s.cues+1
                        s.pulse=1
                    end
                end
            end
            s.won=s.found==3
        end
    elseif s.won then
        s.grant=math.min(1,s.grant+math.max(0,math.min(.1,dt))*.54)
    end
    return s
end
