-- Authored syntax and integration control for an isolated test editor.
-- No automated claim of guest playability or input support.
local self = {}
function self:Start()
  if not self.onServer then return end
  local signal = Scene:GetObjectByName("Signal Rock Beam")
  if not signal then
    Vox:Add(Cylinder(Vec3(0,0,0),Vec3(0,3.8,0),1.2,.82)):ForceStatic():Color(.94,.88,.71):Run()
    Vox:Add(Cylinder(Vec3(0,2,0),Vec3(0,2.7,0),1.08,1.02)):ForceStatic():Color(.92,.24,.14):Run()
    signal = Scene:CreateObject("Signal Rock Beam")
    signal.pos = Vec3(0,4,0)
    signal:AddComponent("VoxelData").syncToClients = true
    Vox:Add(Box(Vec3(1.6,4,0),Vec3(3.2,.24,.24))):Force(signal):Color(1,.68,.12):Run()
  end
  self.beam = signal
  self.angle = 0
end
function self:Update(dt)
  if self.onServer and self.beam then
    self.angle = self.angle + dt * 75
    self.beam.rot = Quat.AngleAxis(self.angle,Vec3(0,1,0))
  end
end
return self
