-- Exercise all gimbal detents, then observe the moving bodies and the
-- actual direction of the optical bore on an independent assembled copy.
local function probeSight(r,other,listen)
    assert(r:bind() and other:bind())
    local spec=r.spec
    local steps=80
    local dt=(1+1e-8)/(steps*spec.rate)
    local trace={step=dt,frames=steps,total=0,maxDistance=0,maxAxis=0,stops={},first={},elapsed=0,firstSeconds={}}
    local proof={moves={},sounds=0,releaseFrames=0}
    local result={mode="index",motion={},timeline=trace,sight=proof}
    local X,Y,Z=Vec3(1,0,0),Vec3(0,1,0),Vec3(0,0,1)
    local axes={x=X,y=Y,z=Z}
    local function sq(v) return v.x*v.x+v.y*v.y+v.z*v.z end
    local function press(key,down) return r:interact(key,down,.15,.65) end
    local sight=spec.sight
    local pan,tilt=0,0
    local function sample(t,release)
        local state=r:drive(t,0,0,0,10)
        if listen then r.sound:mix(state) end
        trace.total=trace.total+1
        trace.elapsed=trace.elapsed+t
        assert(math.abs(state.grant-release)<.00001,"Release started early or too late")
        assert(math.abs(state.az-pan)<.00001 and math.abs(state.el-tilt)<.00001,"Gimbal drift")
        local predicted={}
        for _,p in ipairs(spec.parts) do
            local o=assert(r.bodies[p.id])
            local parent=p.parent and predicted[p.parent]
            local a,k=p.drive[1],p.drive[3]
            local axis=axes[p.drive[2]]
            local pivot=Vec3(p.pivot[1],p.pivot[2],p.pivot[3])
            local shift=p.id==sight.pan and pan or p.id==sight.tube and tilt or release
            if p.window then
                local f=math.max(-1,math.min(1,(2*shift-p.window[1]-p.window[2])/(p.window[2]-p.window[1])))
                shift=.5+.25*f*(3-f*f)
            end
            local travel=a=="slide" and k*shift or 0
            local degrees=a=="swing" and k*shift or 0
            local rot=Quat.AngleAxis(degrees,axis)
            local pos=pivot+axis*travel
            local original=pivot
            local right,up=X,Y
            if parent then
                original=parent.pos+parent.rot*(pivot-parent.pivot)
                right,up=parent.rot*X,parent.rot*Y
                pos=parent.pos+parent.rot*(pos-parent.pivot)
                rot=parent.rot*rot
            end
            predicted[p.id]={pos=pos,rot=rot,pivot=pivot}
            local current=o.localRot
            trace.maxDistance=math.max(trace.maxDistance,sq(o.localPos-pos))
            trace.maxAxis=math.max(trace.maxAxis,sq(rot*X-current*X),sq(rot*Y-current*Y))
            local moved=sq(o.localPos-original)+sq(current*X-right)+sq(current*Y-up)
            result.motion[p.id]=math.max(result.motion[p.id] or 0,moved)
            if moved>1e-8 and not trace.first[p.id] then
                trace.first[p.id]=trace.total
                trace.firstSeconds[p.id]=trace.elapsed
            end
        end
        return state
    end
    local seen={}
    local hits=0
    local duplicates=0
    local function record(state,key)
        local f=r.bodies[sight.tube].localRot*Vec3(0,0,-1)
        local aim=0
        for i,m in ipairs(sight.targets) do
            local o=m.offset
            local d=math.sqrt(o[1]^2+o[2]^2+o[3]^2)
            if (o[1]*f.x+o[2]*f.y+o[3]*f.z)/d>.99999 then
                aim=i
                if seen[i] then duplicates=duplicates+1 else
                    seen[i]=true
                    hits=hits+1
                end
            end
        end
        assert(state.hit==aim and state.cues==hits and state.found==hits and state.won==(hits==3),
            "Barrel direction and survey tally disagree")
        proof.moves[#proof.moves+1]={key=key,aim=aim,found=hits,direction={f.x,f.y,f.z}}
        if #proof.moves<=4 then trace.stops[#proof.moves]=state.slot end
    end
    local function move(key,nextPan,nextTilt)
        assert(press(key,true))
        if key=="use" then assert(press("use",false)) end
        assert(not press("cue",true) and not press("use",true),"Accepted another input during a sighting")
        local a,e=pan,tilt
        local state
        for n=1,steps do
            local x=2*n/steps-1
            local t=.5+.25*x*(3-x*x)
            pan,tilt=a+(nextPan-a)*t,e+(nextTilt-e)*t
            state=sample(dt,0)
            if n<steps then assert(state.running and state.found==hits,"Score changed before the stop") end
        end
        assert(not state.running)
        record(state,key)
    end
    assert(press("reset",true))
    sample(.01,0)
    result.far=r:interact("use",true,12,12)
    assert(not result.far and not r:interact("cue",true,12,12))
    result.close=true
    for row=0,2 do
        if row>0 then move("cue",pan,row*.5) result.cue=true end
        local repeats=1
        for _,m in ipairs(sight.targets) do
            if row==m.pitch and duplicates==0 then repeats=2 end
        end
        for _=1,repeats do
            for _,x in ipairs({1,2,1,0,-1,-2,-1,0}) do
                if hits<3 then move("use",x*.5,row*.5) end
            end
        end
        if hits==3 then break end
    end
    assert(duplicates>0 and r.use.s.won and r.use.s.cues==3)
    proof.repeats=duplicates
    assert(not press("cue",true) and not press("use",true))
    for i=1,144 do
        local s=sample(1/(.54*144),i/144)
        assert(s.cues==3 and s.found==3)
        proof.releaseFrames=i
    end
    local s=sample(.08,1)
    assert(s.won and s.stars==7)
    proof.sounds=s.cues
    result.parts={}
    local count=0
    for _,p in ipairs(spec.parts) do
        local m=result.motion[p.id]
        if p.drive[1]~="fixed" then
            assert(m>1e-8,"Stationary puzzle part "..p.id)
            count=count+1
        else assert(m<1e-8,"Case moved") end
        local o=r.bodies[p.id]
        result.parts[p.id]={x=o.localPos.x,y=o.localPos.y,z=o.localPos.z}
    end
    proof.moved=count
    result.independent=other.use.s.changes==0 and other.use.s.stars==0 and not other.use.s.won and other.use.s.cues==0
    assert(result.independent)
    assert(press("reset",true))
    pan,tilt=0,0
    s=sample(.04,0)
    assert(s.found==0 and s.cues==0 and not s.won and s.stars==0 and s.az==0 and s.el==0)
    trace.maxDistance=math.sqrt(trace.maxDistance)
    trace.maxAxis=math.sqrt(trace.maxAxis)
    assert(trace.maxDistance<.0001 and trace.maxAxis<.0001,"Incorrect puzzle pose")
    if listen then assert(r.sound.events==3 and not r.sound.loop) end
    return result
end
