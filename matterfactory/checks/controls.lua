-- Host doubles for the recipe's Lua controller. The real VM server and player are separate tests.
local vector,rotation={},{}
vector.__index=vector
rotation.__index=rotation
local Vec3=setmetatable({},{__call=function(_,x,y,z) return setmetatable({x=x,y=y,z=z},vector) end})
function Vec3.Lerp(a,b,t) return a+(b-a)*t end
function vector.__add(a,b) return Vec3(a.x+b.x,a.y+b.y,a.z+b.z) end
function vector.__sub(a,b) return Vec3(a.x-b.x,a.y-b.y,a.z-b.z) end
function vector.__mul(v,k) return Vec3(v.x*k,v.y*k,v.z*k) end
local function quat(w,x,y,z) return setmetatable({w=w,x=x,y=y,z=z},rotation) end
function rotation.__mul(a,b)
    if b.w==nil then
        local c=a*quat(0,b.x,b.y,b.z)*quat(a.w,-a.x,-a.y,-a.z)
        return Vec3(c.x,c.y,c.z)
    end
    return quat(a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z,
        a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y,
        a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x,
        a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w)
end
local Quat={}
function Quat.AngleAxis(degrees,v)
    local a=math.rad(degrees)*.5
    local s=math.sin(a)
    return quat(math.cos(a),s*v.x,s*v.y,s*v.z)
end

local function Asset() return {id=true} end
local Audio,util={},{}
function util:makeNetworkedTable(_,initial) return initial end
function Audio:PlaySoundRelative(asset,_,volume,loop)
    assert(asset.id and volume>0 and volume<1)
    return {Stop=function() assert(loop) end}
end
-- @MODULES@
local function instance()
    local scripts={
        ["MF Use"]=use(),["MF Motion"]=motion(),["MF Sound"]=sound(),
        ["MF Recipe"]={manifest=function() return spec end},
    }
    local obj={parts={},pos=Vec3(0,0,0),rot=quat(1,0,0,0),scale=1}
    function obj:FindScript(name) return scripts[name] end
    function obj:GetChild(name) return self.parts[name] end
    for _,p in ipairs(spec.parts) do obj.parts[spec.key.." "..p.id:gsub("_"," ")]={} end
    local r=rig()
    r.component,r.onServer,r.obj={},true,obj
    r:Attach()
    assert(r:bind())
    r.sound.component,r.sound.onClient={},true
    r.sound:Attach()
    return r
end
local primary,other=instance(),instance()
local frames,peaks=0,{}
local function sample(dt,speed,turn)
    local s=primary:drive(dt,speed or 0,turn or 0,0,15)
    primary.sound:mix(primary.net.state)
    local undo=Quat.AngleAxis(math.deg(s.yaw),Vec3(0,1,0))
    local poses={}
    for _,p in ipairs(spec.parts) do
        local o=primary.bodies[p.id]
        local t=undo*(o.localPos+Vec3(-s.x,0,-s.z))
        local q=undo*o.localRot
        poses[p.id]={t=t,q=q,pivot=Vec3(table.unpack(p.pivot))}
        if p.parent then
            local parent=assert(poses[p.parent])
            local rot=parent.q
            local inverse=quat(rot.w,-rot.x,-rot.y,-rot.z)
            t=parent.pivot+inverse*(t+parent.t*(-1))
            q=inverse*q
        end
        local delta=(t.x-p.pivot[1])^2+(t.y-p.pivot[2])^2+(t.z-p.pivot[3])^2+q.x^2+q.y^2+q.z^2
        assert(delta>=0 and delta<10,"Invalid transform")
        if p.drive[1]=="fixed" then assert(delta<1e-12,"Fixed part drifted") end
        local drive,axis,k=table.unpack(p.drive)
        -- Use sum-to-product identities to check displacement from a phased rest pose.
        local halfTurn=s.spin*.5
        local middle=halfTurn+math.rad(p.phase or 0)
        local sine=2*math.cos(middle)*math.sin(halfTurn)
        local lift=math.sin(middle)*math.sin(halfTurn)
        local travel=s.amount
        if p.window then
            local a,b=table.unpack(p.window)
            if travel<=a then travel=0
            elseif travel>=b then travel=1
            else
                -- Normalized cubic with stationary endpoints, evaluated about the midpoint.
                local u=(travel-(a+b)/2)/(b-a)
                travel=.5+u*(1.5-2*u*u)
            end
        end
        if drive=="stroke" or drive=="reciprocate" or drive=="slide" then
            local a=axis=="x" and 1 or axis=="y" and 2 or 3
            local shift=drive=="slide" and travel or drive=="reciprocate" and sine or lift
            assert(math.abs(t[axis]-p.pivot[a]-k*shift)<1e-8,"Follower off its crank phase")
            assert(q.x^2+q.y^2+q.z^2<1e-12,"Incorrect axis on a linear follower")
        elseif drive=="rock" or drive=="sweep" or drive=="swing" then
            local gain=drive=="rock" and sine or drive=="swing" and travel or lift
            local half=math.rad(k*gain)*.5
            -- q and -q represent the same orientation.
            local dot=q.w*math.cos(half)+q[axis]*math.sin(half)
            assert(math.abs(math.abs(dot)-1)<1e-9,"Rocker off its crank phase")
        elseif drive=="spin" then
            local half=s.spin*k*.5
            local dot=q.w*math.cos(half)+q[axis]*math.sin(half)
            assert(math.abs(math.abs(dot)-1)<1e-9,"Rotary joint off its crank phase")
        end
        if drive~="slide" and drive~="stroke" and drive~="reciprocate" then
            assert((t.x-p.pivot[1])^2+(t.y-p.pivot[2])^2+(t.z-p.pivot[3])^2<1e-12,"Pivot drift")
        end
        peaks[p.id]=math.max(peaks[p.id] or 0,delta)
    end
    frames=frames+1
    return s
end
local function run(seconds,speed,turn)
    local elapsed=0
    while elapsed<seconds do
        local dt=1/(frames%2==0 and 73 or 61)
        sample(dt,speed,turn)
        elapsed=elapsed+dt
    end
end
local function press(control,down)
    if spec.frame and spec.frame.fit then return primary:interact(control,down,-1.44,1.55) end
    return primary:interact(control,down,.18,.52)
end
sample(.01)
assert(not primary:interact("use",true,6,6))
assert(not primary:interact("cue",true,6,6))
if spec.frame and spec.frame.fit then
    assert(primary.use:occupied(spec.seat[1],0),"Walking path runs through the saddle")
    assert(not primary:interact("use",true,spec.seat[1],0),"Mounted from inside the vehicle")
end
assert(press("use",true) and not press("use",true))
assert(press("cue",true) and not press("cue",true))
local ride=spec.mode=="ride"
if spec.mode~="spring" then assert(press("use",false)) end
if ride then
    run(2.2,1,-.55)
    local s=primary.use.s
    assert(s.mounted and s.mounting==0 and s.travelled>0 and math.abs(s.yaw)>1e-6)
    if s.speed>.38 then assert(not press("use",true)) end
    assert(press("brake",true))
    run(1.5)
    assert(s.speed==0 and press("brake",false))
    assert(press("use",true) and not s.mounted)
    if spec.frame and spec.frame.fit then
        assert(not primary.use:occupied(s.px,s.pz),"Dismounted into the parked vehicle")
    end
    assert(press("use",false))
elseif spec.mode=="index" then
    local s=primary.use.s
    for turn=1,5 do
        if turn>1 then
            assert(press("use",true))
            assert(press("use",false))
        end
        assert(s.running and not press("use",true))
        run(.48/spec.rate)
        assert(s.running and s.amount>.8 and primary.sound.loop)
        run(.62/spec.rate)
        assert(not s.running and s.slot==turn%4 and s.amount==0 and s.progress==0)
        assert(math.abs(s.spin-turn*math.pi*.5)<1e-8 and not primary.sound.loop)
        local angle=s.spin
        run(.3)
        assert(s.spin==angle)
    end
else
    run(1.18+1/spec.rate)
    assert(primary.use.s.amount==1)
    if spec.mode~="spring" then assert(press("use",true)) end
    assert(press("use",false))
    run(1.18+1/spec.rate)
    assert(primary.use.s.amount==0 and not primary.use.s.running)
end
run(.18)
local expectedCues=1+(primary.use.s.wins or 0)
assert(primary.sound.events==expectedCues and not primary.sound.loop,"Sound state did not settle")
assert(primary.sound.starts>=2 and primary.use.s.cues==expectedCues)
assert(other.use.s.changes==0 and other.use.s.cues==0 and not other.use.s.mounted)
local moving=0
for _,p in ipairs(spec.parts) do
    if p.drive[1]~="fixed" then
        assert(peaks[p.id]>1e-12,"No local motion of "..p.id)
        moving=moving+1
    end
end
assert(press("reset",true))
peaks={}
local s=sample(.01)
assert(s.travelled==0 and not s.mounted and s.cues==0 and s.amount==0 and s.spin==0 and s.steer==0)
for _,d in pairs(peaks) do assert(d<1e-12,"Reset left a part displaced") end
print(frames,moving,primary.sound.starts)
