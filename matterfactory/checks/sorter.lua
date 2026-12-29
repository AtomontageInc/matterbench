-- Issue the exact button transitions on an inserted copy. Observe the voxel
-- bodies, including the three marker directions and the separate release joints.
local function probeSorter(r,other,listen)
    assert(r:bind() and other:bind())
    local spec=r.spec
    local steps=80
    local dt=(1+1e-8)/(steps*spec.rate)
    local trace={step=dt,frames=steps,total=0,maxDistance=0,maxAxis=0,stops={},first={},elapsed=0,firstSeconds={}}
    local proof={moves={},sounds=0,releaseFrames=0}
    local result={mode="index",motion={},timeline=trace,sorter=proof}
    local X,Y,Z=Vec3(1,0,0),Vec3(0,1,0),Vec3(0,0,1)
    local axes={x=X,y=Y,z=Z}
    local function sq(v) return v.x*v.x+v.y*v.y+v.z*v.z end
    local function press(key,down) return r:interact(key,down,.15,.65) end
    local angles={0,0,0}
    local selected=1
    local function sample(t,release)
        local state=r:drive(t,0,0,0,10)
        if listen then r.sound:mix(state) end
        trace.total=trace.total+1
        trace.elapsed=trace.elapsed+t
        assert(math.abs(state.grant-release)<.00001,"Release started early or too late")
        assert(state.selected==selected)
        local predicted={}
        for _,p in ipairs(spec.parts) do
            local o=assert(r.bodies[p.id])
            local parent=p.parent and predicted[p.parent]
            local a,k=p.drive[1],p.drive[3]
            local axis=axes[p.drive[2]]
            local pivot=Vec3(p.pivot[1],p.pivot[2],p.pivot[3])
            local shift=p.dial==0 and state.pointer or release
            if p.window then
                local f=math.max(-1,math.min(1,(2*shift-p.window[1]-p.window[2])/(p.window[2]-p.window[1])))
                shift=.5+.25*f*(3-f*f)
            end
            local travel=a=="slide" and k*shift or 0
            local degrees=a=="spin" and math.deg(angles[p.dial]) or a=="swing" and k*shift or 0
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
    local function readMarkers(state)
        local count=0
        local centres={}
        for _,t in ipairs(spec.sorter.targets) do
            local v=t.offset
            local offset=r.bodies[t.part].localRot*Vec3(v[1],v[2],v[3])
            centres[#centres+1]={offset.x,offset.y}
            local norm=math.sqrt(offset.x*offset.x+offset.y*offset.y)
            if offset.y/norm>.99999 then count=count+1 end
        end
        assert(count==state.aligned and (count==3)==state.won,"Displayed arrows disagree with release")
        return {dial=selected,aligned=count,centres=centres}
    end
    local function turn()
        assert(press("use",true) and press("use",false))
        assert(not press("cue",true) and not press("use",true),"Accepted extra turn before stop")
        local base=angles[selected]
        local state
        for i=1,steps do
            local f=i/steps
            angles[selected]=base+.5*math.pi*f*f*(3-2*f)
            state=sample(dt,0)
        end
        assert(not state.running)
        proof.moves[#proof.moves+1]=readMarkers(state)
        return state
    end
    assert(press("reset",true))
    sample(.01,0)
    result.far=r:interact("use",true,12,12)
    assert(not result.far and not r:interact("cue",true,12,12))
    for j=1,4 do
        local state=turn()
        trace.stops[j]=state.slot
        if j==1 then result.spin=state.spin result.slot=state.slot end
        assert(not state.won and state.cues==0)
    end
    result.close=true
    for i,mark in ipairs(spec.sorter.targets) do
        if i>1 then
            assert(press("cue",true))
            result.cue=true
            selected=i
            for _=1,10 do sample(.024,0) end
            assert(math.abs(r.use.s.pointer-(i-1)/2)<.00001,"Pointer did not reach the dial")
        end
        for _=1,mark.turns do turn() end
        assert(r.use.s.aligned==i)
    end
    assert(r.use.s.won and r.use.s.cues==0)
    assert(not press("cue",true) and not press("use",true))
    for i=1,144 do
        local s=sample(1/(.54*144),i/144)
        assert(s.cues==(i/144>=.57 and 1 or 0))
        proof.releaseFrames=i
    end
    local s=sample(.08,1)
    assert(s.won and s.cues==1)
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
    result.independent=other.use.s.changes==0 and not other.use.s.won and other.use.s.cues==0
    assert(result.independent)
    assert(press("reset",true))
    angles={0,0,0}
    selected=1
    s=sample(.04,0)
    assert(s.aligned==0 and s.cues==0 and not s.won and s.pointer==0)
    trace.maxDistance=math.sqrt(trace.maxDistance)
    trace.maxAxis=math.sqrt(trace.maxAxis)
    assert(trace.maxDistance<.0001 and trace.maxAxis<.0001,"Incorrect puzzle pose")
    if listen then assert(r.sound.events==1 and not r.sound.loop) end
    return result
end
