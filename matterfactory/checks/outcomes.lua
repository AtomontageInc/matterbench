-- Repeat the player commands on the public prefab interface. Judge the
-- stopped marker positions from the actual body rotations, independently
-- of the controller's shaft-angle test.
local function challengeProof(r,other,tests,listen)
    local proof={rounds={},wins=0,steps=0}
    local function press(btn,down)
        assert(r:interact(btn,down,.15,.65),"Challenge input rejected")
    end
    local function tick(dt)
        local state=r:drive(dt,0,0,0,10)
        if listen then r.sound:mix(state) end
        proof.steps=proof.steps+1
        return state
    end
    press("reset",true)
    local s=tick(.01)
    assert(s.attempts==0 and s.wins==0 and s.verdict==0)
    local events=listen and r.sound.events or 0
    for attempt,test in ipairs(tests) do
        press("use",true)
        press("use",false)
        assert(s.running and s.verdict==0)
        for i=1,test.steps do
            tick(test.dt)
            if s.running then assert(s.attempts==attempt-1 and s.verdict==0) end
        end
        if s.mode=="toggle" then
            press("use",true)
            press("use",false)
            assert(s.amount==1 and not s.running and s.verdict==0)
            for i=1,math.ceil(1/test.dt)+2 do
                tick(test.dt)
                if s.amount>0 then assert(s.attempts==attempt-1 and s.verdict==0) end
            end
        end
        local task=r.spec.alignment
        local inside=true
        local angles={}
        for i,mark in ipairs(task.targets) do
            local o=assert(r.bodies[mark.part])
            local v=mark.offset
            local delta=o.localRot*Vec3(v[1],v[2],v[3])
            local x=mark.axis=="x" and 0 or delta.x
            local y=mark.axis=="y" and 0 or delta.y
            local z=mark.axis=="z" and 0 or delta.z
            local dir=mark.aim
            local dot=x*dir[1]+y*dir[2]+z*dir[3]
            local angle=math.acos(math.max(-1,math.min(1,dot/math.sqrt(x*x+y*y+z*z))))
            if angle>task.limit then inside=false end
            angles[i]=math.deg(angle)
        end
        assert(inside==test.win,"Markers stopped at an unexpected angle")
        if inside then proof.wins=proof.wins+1 end
        local verdict=inside and 1 or -1
        -- Holding still cannot award the same win twice.
        for _=1,20 do
            tick(.02)
            assert(not s.running and s.amount==0 and s.attempts==attempt)
            assert(s.wins==proof.wins and s.cues==proof.wins and s.verdict==verdict)
        end
        if listen then assert(r.sound.events==events+proof.wins) end
        proof.rounds[attempt]={angles=angles,verdict=verdict,wins=s.wins,spin=s.spin}
    end
    assert(other.use.s.attempts==0 and other.use.s.wins==0)
    press("reset",true)
    s=tick(.02)
    assert(s.wins==0 and s.attempts==0 and s.verdict==0 and s.cues==0)
    return proof
end
