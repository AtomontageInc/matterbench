-- Observe the already positioned native copy. Keep all geometry in the
-- sight line. An opaque obstruction in a different body must count.
local spec=r.spec
local tube=r.bodies[spec.sight.tube]
local function xyz(p) return {p.x,p.y,p.z} end
local function unit(x,y,z) return tube.localRot*Vec3(x,y,z) end
local f=unit(0,0,-1)
local pivot=h:LocalToWorld(tube.localPos)
local rows={}
local function measure(a,delta,only)
    local answer={origin=xyz(a),delta=xyz(delta),examined=0}
    local best=math.huge
    for _,p in ipairs(spec.parts) do
        if not only or p.id==only then
            local o=assert(r.bodies[p.id])
            local hit=Cast:Ray(a,delta):Force(o):WithMaterial():Run()
            answer.examined=answer.examined+1
            if hit and hit.obj==o then
                local v=hit.pos-a
                local sq=v.x*v.x+v.y*v.y+v.z*v.z
                if sq<best then
                    best=sq
                    answer.part=p.id
                    answer.position=xyz(hit.pos)
                    answer.material=hit.material
                end
            end
        end
    end
    rows[#rows+1]=answer
end
local v=spec.sight.targets[goal].offset
local distance=math.sqrt(v[1]^2+v[2]^2+v[3]^2)
for i=-1,7 do
    local a=i*math.pi/4
    local rim=i<0 and 0 or .012
    measure(pivot-f*.49+unit(rim*math.cos(a),rim*math.sin(a),0),f*(distance+.49))
end
for _,hgt in ipairs({.12,.24}) do
    for i=0,7 do
        local a=i*math.pi/4
        measure(pivot+f*hgt,unit(.22*math.cos(a),.22*math.sin(a),0),spec.sight.tube)
    end
end
