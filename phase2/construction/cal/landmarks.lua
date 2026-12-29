local rows={}
for _,p in ipairs({{-2,40,-2,0,-45,0},{-2,40,0,0,-45,0},{-2,40,2,0,-45,0},{0,40,-2,0,-45,0},{0,40,0,0,-45,0},{0,40,2,0,-45,0},{2,40,-2,0,-45,0},{2,40,0,0,-45,0},{2,40,2,0,-45,0},{-3,6,22,0,-9,0},{-3,6,24,0,-9,0},{-3,6,26,0,-9,0},{-3,6,28,0,-9,0},{-3,6,30,0,-9,0},{-3,6,32,0,-9,0},{-3,6,34,0,-9,0},{-3,6,36,0,-9,0},{-3,6,38,0,-9,0}}) do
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