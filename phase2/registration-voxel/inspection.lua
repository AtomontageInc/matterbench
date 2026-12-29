-- Read-only hosted geometry inspection. Run in the editor with the official run-lua command.
-- Replace these examples with rays for your creation. Set points to {} for inventory only.
-- Each row contains an origin x,y,z and displacement dx,dy,dz in engine world metres.
local points = {{0,54,10,0,0,-12},{-3,48,30,0,-10,0},{-10,58,2,0,-15,0}}
-- First block: active objects, mesh components, voxel components, nonempty, editable, unreadable.
-- Each following bounds row: index, editable, world centre xyz and full size xyz.
-- Second block: kind, hit xyz, distance and editable object flag, in input order.
-- Kinds: 0 miss, 1 common terrain, 2 temporary terrain, 3 object voxel.
-- Terrain flags need separate source and persistence checks. This is not a pass/fail test.
local function components()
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
end
local function probes()
local rows={}
for _,p in ipairs(points) do
 local start=Vec3(p[1],p[2],p[3])
 local direction=Vec3(p[4],p[5],p[6])
 local h=Cast:Ray(start,direction):Run()
 local kind=h and h.type or HitType.Invalid
 local valid=kind==HitType.ObjectVoxel or kind==HitType.StaticCommon or kind==HitType.StaticTmp
 local s=tostring(kind)
 if valid then
  local v=h.obj and h.obj.voxelData
  s=s..string.format(",%.5f,%.5f,%.5f,%.5f,%d",h.pos.x,h.pos.y,h.pos.z,h.distance,(v and v.editable) and 1 or 0)
 else s=s..",,,,," end
 rows[#rows+1]=s
end
return table.concat(rows,"\n")
end
return components().."\n---\n"..probes()
