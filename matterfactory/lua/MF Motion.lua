-- A part's pivot and brush coordinates share the same rest frame.
local self={}
local axes={x=Vec3(1,0,0), y=Vec3(0,1,0), z=Vec3(0,0,1)}
local function vec(a) return Vec3(a[1],a[2],a[3]) end

function self:pose(s,part,carrier)
    local d=part.drive
    local source,axis,k=d[1],axes[d[2]],d[3]
    local angle,shift=0,0
    local offset=math.rad(part.phase or 0)
    local travel=s.amount
    if part.window then
        local a,b=part.window[1],part.window[2]
        local t=math.max(0,math.min(1,(travel-a)/(b-a)))
        travel=t*t*(3-2*t)
    end
    if source=="roll" then angle=-math.deg(s.travelled/k)
    elseif source=="crank" then angle=-math.deg(s.travelled*k/.84)
    elseif source=="steer" then angle=s.steer*k
    elseif source=="spin" then angle=math.deg(s.spin*k)
    elseif source=="wave" then angle=math.sin(s.spin)*k*s.amount
    elseif source=="swing" then angle=travel*k
    elseif source=="pulse" then angle=math.sin(s.pulse*math.pi)*k
    -- Drive followers from the same unwrapped phase as the crank, even while coasting.
    elseif source=="rock" then angle=(math.sin(s.spin+offset)-math.sin(offset))*k
    elseif source=="sweep" then angle=(math.cos(offset)-math.cos(s.spin+offset))*.5*k
    elseif source=="reciprocate" then shift=(math.sin(s.spin+offset)-math.sin(offset))*k
    elseif source=="stroke" then shift=(math.cos(offset)-math.cos(s.spin+offset))*.5*k
    elseif source=="slide" then shift=travel*k end
    local r=Quat.AngleAxis(angle%360,axis)
    if source=="roll" and part.pivot[1]>0 then
        r=Quat.AngleAxis(s.steer*24,axes.y)*r
    end
    local pivot=vec(part.pivot)+axis*shift
    if carrier then
        return carrier.pos+carrier.rot*(pivot-carrier.pivot),carrier.rot*r
    end
    local q=Quat.AngleAxis(-math.deg(s.yaw),axes.y)
    return Vec3(s.x,0,s.z)+q*pivot,q*r
end

function self:apply(s,bodies,parts)
    -- All native volumes remain siblings under the prefab root. Compute the
    -- hierarchy here so no joint reads a transform from a previous frame.
    local poses={}
    for _,p in ipairs(parts) do
        local o=bodies[p.id]
        local carrier=p.parent and assert(poses[p.parent])
        local pos,rot=self:pose(s,p,carrier)
        poses[p.id]={pos=pos,rot=rot,pivot=vec(p.pivot)}
        o.localPos,o.localRot=pos,rot
    end
end

return self
