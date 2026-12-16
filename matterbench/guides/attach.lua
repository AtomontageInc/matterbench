local ob = Scene:GetObjectByName("Benchmark Root")
if ob and ob:FindScript("World") then return "attached" end
local file = nil
for _, a in ipairs(AE:GetAssets()) do
  if AE:AssetPathInMontage(a) == "World.lua" then file = a break end
end
assert(file, "World.lua asset not available")
ob = ob or Scene:CreateObject("Benchmark Root")
ob.save = true
ob:AddScript(file, true)
return "attached"
