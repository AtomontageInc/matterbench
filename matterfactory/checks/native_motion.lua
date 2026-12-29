-- Operate the inserted copy with the public commands. Check each local joint
-- independently of the vehicle transform and any moving parent.
local function probeCopy(r,other)
    assert(r:bind())
    local mode=r.spec.mode
    local reverses=mode=="latch" or mode=="spring"
    local index=mode=="index"
    local px,pz=.15,.65
    if mode=="ride" then px,pz=-1.44,1.55 end
    local far=r:interact("use",true,10,10)
    local close=r:interact("use",true,px,pz)
    local cue=r:interact("cue",true,px,pz)
    local motion={}
    local n,dt=61,.016
    if reverses or index then
        -- At least eight observations in the shortest allowed travel window.
        n=math.max(80,math.ceil(20/r.spec.rate))
        dt=(1+1e-9)/(n*r.spec.rate)
    end
    local trace={step=dt,frames=n,total=0,maxDistance=0,maxAxis=0,maxFraction=0,stops={},first={}}
    local function sq(v) return v.x*v.x+v.y*v.y+v.z*v.z end
    local X,Y=Vec3(1,0,0),Vec3(0,1,0)
    local axes={x=X,y=Y,z=Vec3(0,0,1)}
    local function sample(fraction)
        local step=r:drive(dt,mode=="ride" and 1 or 0,.28,0,10)
        trace.total=trace.total+1
        if reverses then
            trace.maxFraction=math.max(trace.maxFraction,math.abs(step.amount-fraction))
        end
        local q=Quat.AngleAxis(math.deg(step.yaw),Y)
        local carriers={}
        for _,p in ipairs(r.spec.parts) do
            local o=r.bodies[p.id]
            local pos=q*(o.localPos-Vec3(step.x,0,step.z))
            local rot=q*o.localRot
            local pivot=Vec3(p.pivot[1],p.pivot[2],p.pivot[3])
            local center,axisX,axisY=pivot,X,Y
            local parent=p.parent and assert(carriers[p.parent])
            if parent then
                center=parent.pos+parent.rot*(pivot-parent.pivot)
                axisX,axisY=parent.rot*X,parent.rot*Y
            end
            carriers[p.id]={pos=pos,rot=rot,pivot=pivot}
            local diff=sq(pos-center)+sq(rot*X-axisX)+sq(rot*Y-axisY)
            motion[p.id]=math.max(motion[p.id] or 0,diff)
            if diff>1e-8 and not trace.first[p.id] then trace.first[p.id]=trace.total end
            local source,axis,k=p.drive[1],axes[p.drive[2]],p.drive[3]
            if reverses and (source=="swing" or source=="slide") then
                -- Compare with the commanded travel, without reading the motion script.
                local t=fraction
                if p.window then
                    local a,b=p.window[1],p.window[2]
                    if t<=a then t=0 elseif t>=b then t=1 else
                        local u=(t-(a+b)/2)/(b-a)
                        t=.5+u*(1.5-2*u*u)
                    end
                end
                if source=="swing" then
                    local joint=Quat.AngleAxis(t*k,axis)
                    axisX,axisY=joint*X,joint*Y
                    if parent then axisX,axisY=parent.rot*axisX,parent.rot*axisY end
                else
                    local travel=axis*(t*k)
                    center=center+(parent and parent.rot*travel or travel)
                end
                trace.maxDistance=math.max(trace.maxDistance,sq(pos-center))
                trace.maxAxis=math.max(trace.maxAxis,sq(rot*X-axisX),sq(rot*Y-axisY))
            end
        end
    end
    for i=1,n do sample(i/n) end
    local s=r.use.s
    local current={}
    for _,p in ipairs(r.spec.parts) do
        local o=r.bodies[p.id]
        current[p.id]={x=o.pos.x,y=o.pos.y,z=o.pos.z,rot=tostring(o.rot)}
    end
    local report={mode=s.mode,mounted=s.mounted,amount=s.amount,slot=s.slot,spin=s.spin,
        travel=s.travelled,parts=current,far=far,close=close,motion=motion,cue=cue,timeline=trace}
    if reverses then
        assert(r:interact("use",false,px,pz))
        if mode=="latch" then assert(r:interact("use",true,px,pz)) end
        for i=1,n do sample(1-i/n) end
        trace.closed=s.amount
        trace.maxDistance=math.sqrt(trace.maxDistance)
        trace.maxAxis=math.sqrt(trace.maxAxis)
    elseif index then
        trace.stops[1]=s.slot
        for i=2,4 do
            assert(r:interact("use",false,px,pz))
            assert(r:interact("use",true,px,pz))
            for j=1,n do sample(j/n) end
            trace.stops[i]=s.slot
        end
    end
    local u=other.use.s
    report.independent=not u.mounted and u.travelled==0 and u.changes==0
    return report
end
