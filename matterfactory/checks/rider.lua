-- Exercise the current trusted player script against the actual part poses.
local rider=player()
rider.spec=spec
rider.rig={bodies={}}
rider.doll={}
for _,p in ipairs(spec.parts) do rider.rig.bodies[p.id]={} end
for _,id in ipairs(limbs) do rider.doll[id]={} end
local m=motion()
local fit=spec.frame.fit
local peakHand,peakSole,peakJoint,peakLateral=0,0,0,0
local count=0
local X,Y,Z=Vec3(1,0,0),Vec3(0,1,0),Vec3(0,0,1)
local function at(list) return Vec3(table.unpack(list)) end
local function length(v) return math.sqrt(v.x*v.x+v.y*v.y+v.z*v.z) end
local function endpoint(name,d)
    local o=rider.doll[name]
    return o.localPos+o.localRot*(Y*(-d))
end
local function onPart(part,target)
    local o=rider.rig.bodies[part.id]
    return o.localPos+o.localRot*(at(target)-at(part.pivot)),o.localRot
end
local function pose(phase,steer,yaw,lift)
    local s={mounted=true,x=0,z=0,px=0,pz=0,lx=-.4,lz=.63,yaw=yaw,facing=0,
        step=0,mounting=1-lift,travelled=.84*phase,steer=steer,pulse=0,amount=0,spin=0}
    if fit.cart then
        s.step=phase
        s.lx,s.lz=-1.44,1.55
        s.speed=1.6
        s.front=s.travelled/math.cos(math.rad(24*steer))
    end
    m:apply(s,rider.rig.bodies,spec.parts)
    rider:rider(s)
    for _,obj in pairs(rider.doll) do
        assert(length(obj.localPos)<8 and math.abs(length(obj.localRot*Y)-1)<1e-8,"Invalid rider pose")
    end
    if lift~=1 then return end
    count=count+1
    for _,side in ipairs({"r","l"}) do
        local hand=endpoint("forearm"..side,.325)
        if fit.hands then
            local grip=onPart(fit.hands,fit.hands[side])
            peakHand=math.max(peakHand,length(hand-grip-Y*.07))
        end
        peakJoint=math.max(peakJoint,length(endpoint("arm"..side,.315)-rider.doll["forearm"..side].localPos),
            length(endpoint("thigh"..side,.40)-rider.doll["shin"..side].localPos),
            length(endpoint("shin"..side,.40)-rider.doll["boot"..side].localPos))
        if fit.feet then
            local pad=fit.feet[side]
            local centre,rot=onPart(pad.body or fit.feet,pad.at)
            local a,b,r=table.unpack(pad.support)
            local top=centre.y+a*math.abs((rot*X).y)+b*math.abs((rot*Y).y)+r
            local shoe=rider.doll["boot"..side]
            local sole=shoe.localPos+shoe.localRot*Vec3(.024,-.092,0)
            peakSole=math.max(peakSole,math.abs(sole.y-top))
            peakLateral=math.max(peakLateral,length(Vec3(sole.x-centre.x,0,sole.z-centre.z)))
        end
    end
end
for j=0,16 do pose(0,0,.61,j/16) end
for k=-4,4 do
    for j=0,47 do pose(j*math.pi/24,k/4,j*.12,1) end
end
print(count,peakHand,peakSole,peakLateral,peakJoint)
-- Two renderable joint sets, one stationary and one in a left turn.
local function joints(group)
    for id,o in pairs(group) do
        local pos,q=o.localPos,o.localRot
        local x,y,z=q*X,q*Y,q*Z
        print(id,pos.x,pos.y,pos.z,x.x,x.y,x.z,y.x,y.y,y.z,z.x,z.y,z.z)
    end
end
for _,p in ipairs({{0,0},{1.73,.78}}) do
    pose(p[1],p[2],0,1)
    print("sample")
    joints(rider.rig.bodies)
    joints(rider.doll)
end
