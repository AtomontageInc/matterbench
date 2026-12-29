-- A physical depth plot. Each character records one cast into the actual volume.
local ob = assert(Scene:GetObjectByName("MatterBench ring probe"))
local rows = {}
local dir = Vec3(0,-0.8,-0.6)
local center = Vec3(0,20,0)
local symbols = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"
for j = -34,34 do
    local row = {}
    for i = -36,36 do
        local from = center - dir*.6 + Vec3(i,-.6*j,.8*j)/128
        local h = Cast:Ray(from,dir*1.2):Force(ob):Run()
        if h then
            local d=(from.y-h.pos.y)/.8
            local q=math.floor((d-.6)*128+.5)+33
            assert(q>=1 and q<=64)
            row[#row+1]=string.sub(symbols,q,q)
        else
            row[#row+1]="."
        end
    end
    rows[#rows+1]=table.concat(row)
end
return "NATIVE_START" .. json.stringify(rows) .. "NATIVE_END"
