local meshes,volumes,objects,canEdit,failed=0,0,0,0,0
local nonempty,lines=0,{}
for _,o in pairs(Scene:GetAllObjects()) do
 if o.activeInHierarchy then
  objects=objects+1
  local m=o:GetComponents("Mesh")
  for _,c in pairs(m or {}) do if c.activeInHierarchy~=false then meshes=meshes+1 end end
  local v=o.voxelData
  if v and v.enabled then
   volumes=volumes+1
   local ok,b=pcall(function() return v.data and v.data.hasAnyVoxels end)
   if ok and b then
    nonempty=nonempty+1
    if v.editable then canEdit=canEdit+1 end
    local center,size=v:GetAABounds()
    if #lines<160 then
     lines[#lines+1]=string.format("%d,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f",nonempty,v.editable and 1 or 0,center.x,center.y,center.z,size.x,size.y,size.z)
    end
   elseif not ok then failed=failed+1 end
  end
 end
end
return string.format("%d,%d,%d,%d,%d,%d",objects,meshes,volumes,nonempty,canEdit,failed).."\n"..table.concat(lines,"\n")