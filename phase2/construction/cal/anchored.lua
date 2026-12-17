local rows={}
for _,p in ipairs({{-1.6,54,10,0,0,-12},{-0.8,54,10,0,0,-12},{0,54,10,0,0,-12},{0.8,54,10,0,0,-12},{1.6,54,10,0,0,-12},{-3,48,22,0,-10,0},{-3,48,24,0,-10,0},{-3,48,26,0,-10,0},{-3,48,28,0,-10,0},{-3,48,30,0,-10,0},{-3,48,32,0,-10,0},{-3,48,34,0,-10,0},{-3,48,36,0,-10,0},{-3,48,38,0,-10,0},{-11,58,2,0,-15,0},{-10,58,2,0,-15,0},{-9,58,2,0,-15,0}}) do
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