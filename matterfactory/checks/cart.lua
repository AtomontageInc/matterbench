-- Observe the newly inserted copy through the same public commands as the operator.
-- Compare each wheel, fork, cover and shelf with the commanded motion every step.
local function probeCart(r,other,listen)
    assert(r:bind() and other:bind())
    local spec=r.spec
    local dt=.02
    local trace={step=dt,total=0,first={},maxDistance=0,maxAxis=0,maxFraction=0}
    local proof={served=0,blocked=0,forward=0,reverse=0}
    local a={mode="ride",motion={},timeline=trace,cart=proof,parts={}}
    local X,Y,Z=Vec3(1,0,0),Vec3(0,1,0),Vec3(0,0,1)
    local axes={x=X,y=Y,z=Z}
    local function sq(v) return v.x*v.x+v.y*v.y+v.z*v.z end
    local expected,front,heading=0,0,0
    local function frame(throttle,steer,opening)
        local s=r:drive(dt,throttle,steer,0,10.2)
        if listen then r.sound:mix(s) end
        trace.total=trace.total+1
        trace.maxFraction=math.max(trace.maxFraction,math.abs(s.amount-opening))
        local ds=s.speed*dt
        local angle=math.rad(s.steer*24)
        expected=expected+ds
        front=front+ds/math.cos(angle)
        heading=heading-ds*math.tan(angle)/spec.frame.fit.base
        assert(math.abs(s.travelled-expected)<1e-6 and math.abs(s.front-front)<1e-6
            and math.abs(s.yaw-heading)<1e-6,"Inconsistent path length or yaw")
        local inv=Quat.AngleAxis(math.deg(s.yaw),Y)
        local carriers={}
        for _,p in ipairs(spec.parts) do
            local o=assert(r.bodies[p.id])
            local drive,k=p.drive[1],p.drive[3]
            local ax=axes[p.drive[2]]
            local pos=inv*(o.localPos-Vec3(s.x,0,s.z))
            local rot=inv*o.localRot
            local pivot=Vec3(p.pivot[1],p.pivot[2],p.pivot[3])
            local base=Quat.AngleAxis(0,Y)
            local origin=pivot
            local parent=p.parent and carriers[p.parent]
            if parent then
                base=parent.rot
                origin=parent.pos+base*(pivot-parent.pivot)
            end
            local t=opening
            if p.window then
                local u=math.max(-1,math.min(1,(2*t-p.window[1]-p.window[2])/(p.window[2]-p.window[1])))
                t=.5+.25*u*(3-u*u)
            end
            local requested=origin
            local wanted=base
            if drive=="slide" then requested=origin+base*(ax*(k*t))
            elseif drive=="swing" then wanted=base*Quat.AngleAxis(k*t,ax)
            elseif drive=="steer" then wanted=Quat.AngleAxis(24*s.steer,Y)
            elseif drive=="roll" then
                local travel=p.pivot[1]>0 and front or expected-p.pivot[3]*heading
                wanted=Quat.AngleAxis(-math.deg(travel/k),Z)
                if p.pivot[1]>0 then wanted=Quat.AngleAxis(24*s.steer,Y)*wanted end
            end
            carriers[p.id]={pos=requested,rot=wanted,pivot=pivot}
            trace.maxDistance=math.max(trace.maxDistance,sq(pos-requested))
            trace.maxAxis=math.max(trace.maxAxis,sq(rot*X-wanted*X),sq(rot*Y-wanted*Y))
            local delta=sq(pos-origin)+sq(rot*X-base*X)+sq(rot*Y-base*Y)
            a.motion[p.id]=math.max(a.motion[p.id] or 0,delta)
            if delta>1e-8 and not trace.first[p.id] then trace.first[p.id]=trace.total end
            if opening==1 then a.parts[p.id]={x=pos.x,y=pos.y,z=pos.z} end
        end
        return s
    end
    local function press(key,value)
        local s=r.use.s
        return r:interact(key,value,s.px,s.pz)
    end
    local function repeatDrive(n,f,t)
        local s
        for i=1,n do s=frame(f,t,0) end
        return s
    end
    assert(press("reset",true))
    a.far=r:interact("use",true,12,12)
    assert(not a.far and not r:interact("cue",true,12,12))
    assert(not r:interact("use",true,1.67,0),"Took the handle from the front")
    assert(press("reset",true))
    a.close=press("use",true)
    assert(a.close and not press("use",true) and press("use",false))
    local s=repeatDrive(96,1,.62)
    a.mounted=s.mounted
    assert(a.mounted and s.mounting==0 and s.speed>.1 and s.travelled>.3)
    assert(not press("cue",true) and not press("use",true),"Unlocked a rolling cart")
    assert(press("brake",true))
    s=repeatDrive(20,1,-.4)
    assert(s.speed==0 and press("brake",false))
    proof.forward=s.travelled
    proof.turn=s.yaw
    s=repeatDrive(38,-1,-.42)
    assert(s.speed<0 and press("brake",true))
    s=repeatDrive(18,-1,0)
    assert(s.speed==0 and press("brake",false))
    proof.reverse=proof.forward-s.travelled
    assert(proof.reverse>.03)
    a.travel=s.travelled
    a.cue=press("cue",true)
    assert(a.cue and not press("cue",true))
    local x,z=s.x,s.z
    for i=1,80 do
        s=frame(1,1,math.min(1,i*dt*.63))
        assert(s.speed==0 and s.x==x and s.z==z)
        proof.blocked=proof.blocked+1
        if i==37 then assert(not press("cue",true)) end
    end
    assert(s.amount==1 and s.cues==1)
    a.amount=s.amount
    assert(press("use",true) and press("use",false))
    s=frame(0,0,1)
    assert(not s.mounted and s.amount==1 and not r.use:occupied(s.px,s.pz))
    proof.served=1
    assert(press("cue",true))
    for i=1,80 do s=frame(0,0,math.max(0,1-i*dt*.63)) end
    assert(s.cues==2 and s.amount==0)
    trace.closed=s.amount
    proof.sounds=s.cues
    a.independent=other.use.s.changes==0 and other.use.s.travelled==0 and other.use.s.cues==0
    assert(a.independent and press("reset",true))
    expected,front,heading=0,0,0
    s=frame(0,0,0)
    assert(s.travelled==0 and s.front==0 and not s.mounted and s.cues==0)
    if listen then assert(r.sound.events==2 and not r.sound.loop) end
    local moved=0
    for _,p in ipairs(spec.parts) do
        if p.drive[1]~="fixed" then
            assert(a.motion[p.id]>1e-8,"Stationary part "..p.id)
            moved=moved+1
        else assert(a.motion[p.id]<1e-8,"Frame moved relative to root") end
    end
    proof.moved=moved
    trace.frames=trace.total
    trace.maxDistance=math.sqrt(trace.maxDistance)
    trace.maxAxis=math.sqrt(trace.maxAxis)
    assert(trace.maxDistance<.0001 and trace.maxAxis<.0001 and trace.maxFraction<1e-6)
    return a
end
