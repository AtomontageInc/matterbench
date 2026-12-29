local pose=self.pose
function self:pose(s,part,parent)
    local u=s.grant
    if part.id==s.panBody then u=s.az end
    if part.id==s.tubeBody then u=s.el end
    return pose(self,{x=s.x,yaw=s.yaw,z=s.z,spin=0,amount=u},part,parent)
end
