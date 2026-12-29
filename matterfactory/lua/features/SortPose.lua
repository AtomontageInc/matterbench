-- Each dial retains its own unwrapped phase. The hands, roof and carriage
-- can only act during the solved stroke.
local dialKeys={"dial1","dial2","dial3"}
local pose=self.pose
function self:pose(s,p,parent)
    local phase=p.dial and p.dial~=0 and s[dialKeys[p.dial]] or 0
    return pose(self,{x=s.x,yaw=s.yaw,z=s.z,spin=phase,amount=p.dial==0 and s.pointer or s.grant},p,parent)
end
