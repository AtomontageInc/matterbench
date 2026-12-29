-- MatterFactory 1 · pure Lua driver. Distances are metres. Positive X is forward.
-- Bind your own inputs to :begin(), :button(), :step(). The player is replaceable.
local self = {}
local function clamp(x,lo,hi) return math.max(lo,math.min(hi,x)) end
local function toward(a,b,delta) return a+clamp(b-a,-delta,delta) end

function self:begin(recipe)
    self.spec = recipe
    self:reset()
    return self.s
end

function self:reset()
    self.s = {
        x=0, z=0, yaw=0, steer=0, speed=0, travelled=0, spin=0, amount=0,
        running=false, mounted=false, mounting=0, braking=false, pressed=false, slot=0, progress=0, turns=0,
        px=-1.44, pz=1.55, facing=-.78, step=0, pulse=0, age=0, cues=0, changes=0,
        lx=-1.44, lz=1.55, mode=self.spec.mode
    }
end

function self:near()
    local s=self.s
    return s.mounted or (s.px-s.x)^2+(s.pz-s.z)^2 <= 2.15^2
end

-- A conservative parked silhouette in the vehicle's local XZ frame. This
-- limits the demonstration walker. The host still owns world collisions.
function self:occupied(x,z)
    local s=self.s
    local dx,dz=x-s.x,z-s.z
    local fit=self.spec.frame and self.spec.frame.fit
    if not (fit and fit.parking) then return dx*dx+dz*dz<.42^2 end
    local c,b=math.cos(s.yaw),math.sin(s.yaw)
    local i=2*(math.floor((c*dx+b*dz)*20)+48)+1
    local side=(c*dz-b*dx)*1000
    local data=fit.parking.extent
    return data[i]~=nil and side>data[i] and side<data[i+1]
end

function self:button(name,down)
    local s=self.s
    if name=="reset" and down then self:reset() return true end
    if name=="brake" then s.braking=down return true end
    if name=="use" and not down then
        s.pressed=false
        if s.mode=="spring" then s.running=false end
        return true
    end
    if not down or not self:near() then return false end
    if name=="cue" and s.pulse<0.7 then
        s.cues=s.cues+1
        s.pulse=1
        return true
    end
    if name~="use" or s.pressed or s.mounting>0 then return false end
    if s.mode=="index" then
        if s.running then return false end
        s.running=true
    elseif s.mode=="ride" then
        if s.mounted then
            if math.abs(s.speed)>.38 then return false end
            s.mounted=false
            s.speed, s.steer = 0,0
            local fit=self.spec.frame and self.spec.frame.fit
            local at=fit and fit.parking and fit.parking.exit_z or .82
            s.px,s.pz=s.x-math.sin(s.yaw)*at, s.z+math.cos(s.yaw)*at
            s.facing=s.yaw
        else
            if self:occupied(s.px,s.pz) then return false end
            s.lx,s.lz=s.px,s.pz
            s.mounted=true
            s.mounting=1
        end
    else
        s.running=not s.running
    end
    s.pressed=true
    s.changes=s.changes+1
    return true
end

function self:step(dt,forward,turn,heading,limit)
    local s=self.s
    dt=clamp(dt,0,.1)
    forward,turn=clamp(forward,-1,1),clamp(turn,-1,1)
    s.age=s.age+dt
    s.pulse=math.max(0,s.pulse-dt*3)
    if s.mounted then
        s.mounting=math.max(0,s.mounting-dt/.46)
        local throttle=math.max(0,forward)
        local stop=s.braking or forward<-.1
        s.steer=toward(s.steer,-turn,dt*4.8)
        local target=(stop or s.mounting>0) and 0 or throttle*self.spec.rate
        s.speed=toward(s.speed,target,dt*(stop and 8.5 or (target>0 and 2.9 or 1.05)))
        local delta=s.speed*dt
        local angle=s.yaw-delta*s.steer*.57
        local x,z=s.x+math.cos(angle)*delta,s.z+math.sin(angle)*delta
        if limit and (math.abs(x)>limit or math.abs(z)>limit) then
            -- Stationary steering lets the rider turn away from the test pad edge.
            s.speed=0
            s.yaw=s.yaw-s.steer*dt*2.35
        else
            s.x,s.z,s.yaw=x,z,angle
            s.travelled=s.travelled+delta
        end
        s.px,s.pz=s.x,s.z
    else
        local n=math.max(1,math.sqrt(turn*turn+forward*forward))
        local dx=(math.cos(heading)*forward-math.sin(heading)*turn)*2.1*dt/n
        local dz=(math.sin(heading)*forward+math.cos(heading)*turn)*2.1*dt/n
        local x,z=s.px+dx,s.pz+dz
        local blocked=self:occupied(x,z)
        if not blocked and (not limit or math.max(math.abs(x),math.abs(z))<limit+(s.mode=="ride" and 1.65 or .85)) then
            s.px,s.pz=x,z
            if math.abs(dx)+math.abs(dz)>.0001 then
                s.facing=math.atan(dz,dx)
                s.step=s.step+math.sqrt(dx*dx+dz*dz)*5.6
            end
        end
    end
    local rate=self.spec.rate
    if s.mode=="index" then
        if s.running then
            s.progress=math.min(1,s.progress+rate*dt)
            if s.progress==1 then
                s.turns=s.turns+1
                s.slot=s.turns%4
                s.progress=0
                s.running=false
            end
            -- A four-lobed cam lifts the follower during each quarter turn.
            -- Stop on an exact detent and keep that selection until the next press.
            local f=s.progress*s.progress*(3-2*s.progress)
            s.amount=math.sin(math.pi*f)^2
            -- Keep the phase unwrapped so a client never interpolates backwards.
            s.spin=(s.turns+f)*math.pi*.5
        end
        return s
    end
    local slope=s.mode=="toggle" and 1.1 or rate
    s.amount=toward(s.amount,s.running and 1 or 0,slope*dt)
    s.spin=s.spin+rate*s.amount*dt*math.pi*2
    return s
end

return self
