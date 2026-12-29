-- Push from the back with both hands. The display has a parking interlock.
local reset,button,step=self.reset,self.button,self.step

function self:reset()
    reset(self)
    self.s.front=0
end

function self:behind()
    local s=self.s
    return (s.px-s.x)*math.cos(s.yaw)+(s.pz-s.z)*math.sin(s.yaw)<=self.spec.seat[1]+.065
        and not self:occupied(s.px,s.pz)
end

function self:button(name,down)
    if not down or (name~="use" and name~="cue") then return button(self,name,down) end
    local s=self.s
    if not self:near() or s.mounting>0 or math.abs(s.speed)>.001 then return false end
    if name=="cue" then
        if s.amount>0 and s.amount<1 or (not s.mounted and self:occupied(s.px,s.pz)) then return false end
        if not button(self,"cue",true) then return false end
        s.running=not s.running
    else
        if s.pressed then return false end
        if s.mounted then
            local dx=self.spec.seat[1]
            s.px,s.pz=s.x+math.cos(s.yaw)*dx,s.z+math.sin(s.yaw)*dx
            s.mounted,s.facing,s.speed=false,s.yaw,0
        else
            if not self:behind() then return false end
            s.lx,s.lz=s.px,s.pz
            s.mounted,s.mounting=true,1
        end
        s.pressed=true
    end
    s.changes=s.changes+1
    return true
end

function self:step(dt,forward,turn,heading,limit)
    local s=self.s
    dt=clamp(dt,0,.1)
    local amount=toward(s.amount,s.running and 1 or 0,dt*.63)
    if not s.mounted then
        step(self,dt,forward,turn,heading,limit)
        s.amount=amount
        s.spin=0
        return s
    end
    s.age=s.age+dt
    s.pulse=math.max(0,s.pulse-dt*3)
    s.amount=amount
    s.mounting=math.max(0,s.mounting-dt/.62)
    local locked=s.mounting>0 or s.running or amount>0
    local slow=locked or s.braking
    s.steer=toward(s.steer,locked and 0 or clamp(-turn,-1,1),dt*4.8)
    local target=slow and 0 or clamp(forward,-.52,1)*self.spec.rate
    s.speed=toward(s.speed,target,dt*(slow and 7 or (target==0 and 3.4 or 2.45)))
    local ds=s.speed*dt
    -- Pure rolling on the midline of the rear axle, with a swivelling front wheel.
    local fork=math.rad(24*s.steer)
    local delta=-ds*math.tan(fork)/self.spec.frame.fit.base
    local mid=s.yaw+.5*delta
    local length=math.abs(delta)<1e-8 and ds or ds*math.sin(delta*.5)/(.5*delta)
    local x,z=s.x+math.cos(mid)*length,s.z+math.sin(mid)*length
    if limit and (math.abs(x)>limit or math.abs(z)>limit) then
        s.speed=0
    else
        s.x,s.z,s.yaw=x,z,s.yaw+delta
        s.travelled=s.travelled+ds
        s.front=s.front+ds/math.cos(fork)
        s.step=s.step+ds*5.6
    end
    local dx=self.spec.seat[1]
    s.px,s.pz=s.x+math.cos(s.yaw)*dx,s.z+math.sin(s.yaw)*dx
    s.facing=s.yaw
    return s
end
