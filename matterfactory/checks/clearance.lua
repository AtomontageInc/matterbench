-- Export poses of the trusted demo scripts for a separate spatial check.
local rider=player()
rider.spec=spec
rider.rig={bodies={}}
rider.doll={}
for _,p in ipairs(spec.parts) do rider.rig.bodies[p.id]={} end
for _,id in ipairs(limbs) do rider.doll[id]={} end
local m,controls=motion(),use()
controls:begin(spec)
local X,Y,Z=Vec3(1,0,0),Vec3(0,1,0),Vec3(0,0,1)
local function joints(group)
    for id,o in pairs(group) do
        local pos,q=o.localPos,o.localRot
        local x,y,z=q*X,q*Y,q*Z
        print(id,pos.x,pos.y,pos.z,x.x,x.y,x.z,y.x,y.y,y.z,z.x,z.y,z.z)
    end
end
local function pose(family,phase,turn,lift,px,pz,pulse)
    local s={mounted=true,x=0,z=0,px=0,pz=0,lx=px,lz=pz,yaw=0,facing=0,
        step=0,mounting=1-lift,travelled=.84*phase,steer=turn,pulse=pulse or 0,amount=0,spin=0}
    if spec.frame.fit.cart then
        s.step=phase
        s.speed=family=="ride" and 1.6 or 0
        s.front=s.travelled/math.cos(math.rad(24*turn))
        if family=="cue" then s.amount=phase*12/(23*math.pi) end
    end
    m:apply(s,rider.rig.bodies,spec.parts)
    rider:rider(s)
    print("@sample",family,phase,turn,lift,px,pz,pulse or 0)
    joints(rider.rig.bodies)
    joints(rider.doll)
end
local function mount(name,x,z)
    if controls:occupied(x,z) or (spec.frame.fit.cart and x>spec.seat[1]+.065) then
        print("@blocked",name) return
    end
    for t=0,32 do pose(name,0,0,t/32,x,z,0) end
end
mount("start",controls.s.px,controls.s.pz)
if spec.frame.fit.cart then
    local x=spec.seat[1]
    mount("remount",x,0)
    mount("left",x,-1.34)
    mount("right",x,1.34)
else
    mount("remount",0,spec.frame.fit.parking.exit_z)
    mount("left",-.4,-.73)
    mount("right",-.4,.73)
end
mount("front",-.12,.84)
for k=-4,4 do
    for n=0,47 do pose("ride",n*math.pi/24,k/4,1,0,0,0) end
end
for k=-1,1 do
    for n=0,23 do pose("cue",n*math.pi/12,k,1,0,0,.5) end
end
