if self.view==1 then
        -- Look down the shaft from inside the brass objective.
        local u=self.spec.sight.pivot
        local a,e=math.rad(s.az*48),math.rad(s.el*36)
        local f=Vec3(math.sin(a)*math.cos(e),math.sin(e),-math.cos(a)*math.cos(e))
        self.camera.obj.pos=base+point(u)+Vec3(s.x,0,s.z)+f*.345
        self.camera.obj.rot=Quat.LookAt(f)
        self.aim=a-math.pi*.5
        return
    end
