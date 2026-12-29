-- Each rear hub travels a different distance on a turn.
local pose=self.pose
function self:pose(s,part,carrier)
    if part.drive[1]=="roll" then
        local x,z=part.pivot[1],part.pivot[3]
        local d=x>0 and (s.front or s.travelled) or s.travelled-z*s.yaw
        return pose(self,{x=s.x,z=s.z,yaw=s.yaw,steer=s.steer,travelled=d,amount=s.amount},part,carrier)
    end
    return pose(self,s,part,carrier)
end
