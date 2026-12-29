-- Replay numeric inputs through the same Lua routines that drive a native demo.
-- @RUN@
local controls,m,r=use(),motion(),player()
r.spec=spec
r.rig={bodies={}}
r.doll={}
for _,p in ipairs(spec.parts) do r.rig.bodies[p.id]={} end
for _,id in ipairs(limbs) do r.doll[id]={} end
controls:begin(spec)
local X,Y,Z=Vec3(1,0,0),Vec3(0,1,0),Vec3(0,0,1)
local function output(id,o)
    local p,q=o.localPos,o.localRot
    local x,y,z=q*X,q*Y,q*Z
    print(id,p.x,p.y,p.z,x.x,x.y,x.z,y.x,y.y,y.z,z.x,z.y,z.z)
end
for _,row in ipairs(inputs) do
    local dt,forward,steer,heading,brake,button=table.unpack(row)
    local accepted=false
    if button~="" then
        accepted=controls:button(button,true)
        if button=="use" then controls:button(button,false) end
    end
    controls:button("brake",brake)
    local s=controls:step(dt,forward,steer,heading,10.2)
    m:apply(s,r.rig.bodies,spec.parts)
    r:rider(s)
    local row={accepted and 1 or 0,s.mounted and 1 or 0,s.x,s.z,s.yaw,s.px,s.pz,
          s.speed,s.steer,s.travelled,s.mounting,s.pulse,s.facing,s.step}
    if spec.frame.fit.cart then
        row[15],row[16],row[17]=s.amount,s.front,s.cues
    end
    print("sample",table.unpack(row))
    for _,p in ipairs(spec.parts) do output(p.id,r.rig.bodies[p.id]) end
    for _,id in ipairs(limbs) do output("@"..id,r.doll[id]) end
end
