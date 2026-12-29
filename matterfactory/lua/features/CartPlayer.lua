-- Step up to the grips on foot. Keep both shoes on a walking cycle,
-- with the two hands continuously constrained to the moving handle.
function self:rider(s)
    local doll=self.doll
    local q=yaw(s.mounted and s.yaw or s.facing)
    local hip=Vec3(s.px,.852,s.pz)
    local gait=s.step
    local weight=1
    local hands=self.spec.frame.fit.hands
    local reach=0
    if s.mounted then
        local t=1-s.mounting
        local take=clamp((t-.67)/.33,0,1)
        reach=take*take*(3-2*take)
        local walk=math.min(1,t/.8)
        local target=Vec3(s.x,0,s.z)+q*point(self.spec.seat)
        local start=Vec3(s.lx,.852,s.lz)
        hip=Vec3.Lerp(start,target,walk*walk*(3-2*walk))
        weight=math.min(1,math.abs(s.speed or 0)*1.3)
        if walk<1 then
            local diff=target-start
            weight=math.min(1,math.sqrt(dot(diff,diff))*3)*math.sin(walk*math.pi)
            gait=walk*math.pi*3
        end
    end
    local function pose(name,offset,angle,orientation)
        local o=doll[name]
        if self.onClient then o.receiveTransform=false end
        o.localPos=hip+q*offset
        o.localRot=q*(orientation or rot(angle))
    end
    local lean=-9*reach
    pose("pilot",Vec3(0,0,0),lean)
    for _,side in ipairs({-1,1}) do
        local id=side==1 and "r" or "l"
        local ax=.212*side*math.sin(gait)*weight
        local ay=-.762+.12*math.max(0,side*math.cos(gait)-.11)*weight
        local z=side*.101
        local length=math.sqrt(ax*ax+ay*ay)
        local spread=math.sqrt(math.max(0,.40^2-length^2*.25))
        local kx,ky=ax*.5-ay/length*spread,ay*.5+ax/length*spread
        pose("thigh"..id,Vec3(0,0,z),math.deg(math.atan(kx,-ky)))
        pose("shin"..id,Vec3(kx,ky,z),math.deg(math.atan(ax-kx,ky-ay)))
        pose("boot"..id,Vec3(ax,ay,z),0)
        local shoulder=rot(lean)*Vec3(0,.41,side*.206)
        local hand=rot(-16*side*math.sin(gait)*weight)*Vec3(.121,-.592,0)
        local target=point(hands[id])-point(self.spec.seat)+Y*.07-shoulder
        hand=hand*(1-reach)+target*reach
        local joint=elbow(hand,side)
        pose("arm"..id,shoulder,0,aim(joint))
        pose("forearm"..id,shoulder+joint,0,aim(hand-joint))
    end
end
