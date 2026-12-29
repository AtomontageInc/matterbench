-- Separate single-player proving ground. This script stays OUTSIDE the prefab.
local self={}
local Y,Z=Vec3(0,1,0),Vec3(0,0,1)
local function yaw(a) return Quat.AngleAxis(-math.deg(a),Y) end
local function rot(a) return Quat.AngleAxis(a,Z) end
local function clamp(x,a,b) return math.max(a,math.min(b,x)) end
local function valid(n) return type(n)=="number" and n==n and math.abs(n)<100000 end
local function point(a) return Vec3(a[1],a[2],a[3]) end

function self:Attach()
    self.component.syncToClients=true
    self.net=util:makeNetworkedTable(self,{asset=false,base=false})
    self.forward,self.turn,self.heading,self.age=0,0,0,1
    self.view,self.pan,self.tilt,self.timer=0,0,0,1
end

function self:Start()
    self:setup()
end

function self:setup()
    if self.enabled then return end
    local a=Services.actions
    local pad=assert(Scene:GetObjectByName("@@KEY@@ Controls"))
    self.touch=assert(pad:FindScript("Touch Controls"))
    local ride=@@RIDE@@
    self.buttons={
        {"mfUse",ride and "Ride" or "@@USE@@",{"E","Mouse Left"},.839,.565,64},
        {"mfCue","@@CUE@@",{"J"},.651,.565,54},
        {"mfHome","Reset",{"R"},.84,.235,52},
        {"mfView","View",{"O"},.65,.235,52}
    }
    if ride then table.insert(self.buttons,{"mfStop","Brake",{"Space"},.738,.778,60}) end
    for _,b in ipairs(self.buttons) do
        a:define({id=b[1],label=b[2],group="Workshop",keys=b[3]})
    end
    if self.onServer then
        if FPSGame then FPSGame.active=false end
        local asset=assert(Scene:GetObjectByName("@@KEY@@"))
        self.net.asset=asset
        self.net.base=self.obj.pos
        if not self.touch.specs.Move then
            self.touch:addJoystick("Move",{action="move",percPos=Vec2(.17,.715),sizeDp=105,deadZone=.08})
            self.touch:addDragger("Look",{action="look"})
            for _,b in ipairs(self.buttons) do
                self.touch:addButton(b[2],{action=b[1],percPos=Vec2(b[4],b[5]),sizeDp=b[6],dragsCamera=false})
            end
        end
    else
        local camera=Scene:CreateObject("Workshop Camera")
        self.camera=camera:AddComponent("Camera")
        self.camera.fovY=38
        editor:setPlayCamera(self.camera,Client:GetID())
        if SetRelativeMouseModeWebFix then SetRelativeMouseModeWebFix(false) end
    end
    self.enabled=true
end

function self:connect()
    if self.linked then return true end
    local asset=self.net.asset
    if not asset or not self.net.base then return end
    if self.onClient then
        self.obj.receiveTransform=false
        self.obj.pos=self.net.base
    end
    self.rig=asset:FindScript("MF Rig")
    if not self.rig or not self.rig:bind() then return end
    self.spec=self.rig.spec
    self.doll={}
    for _,p in ipairs(asset:FindScript("MF Recipe"):stage()) do
        local o=self.obj:GetChild("@@KEY@@ Demo "..p.id)
        if not o then return end
        self.doll[p.id]=o
    end
    self.linked=true
    return true
end

function self:command(f,t,h,hold,stop,cue,reset,from)
    if not self.onServer or not self:connect() then return end
    if Server:GetClients()[1]~=from then return end
    if not (valid(f) and valid(t) and valid(h)) then return end
    self.age=0
    self.forward,self.turn,self.heading=clamp(f,-1,1),clamp(t,-1,1),h
    if reset==true then
        self.rig:interact("reset",true)
        self.forward,self.turn=0,0
    end
    if hold~=self.wasHeld then self.rig:interact("use",hold==true) end
    self.wasHeld=hold
    if stop~=self.wasBraking then self.rig:interact("brake",stop==true) end
    self.wasBraking=stop
    if cue==true then self.rig:interact("cue",true) end
end

-- Aim a limb modelled along local -Y without twisting it around the carrier.
local function aim(v)
    local span=math.sqrt(v.x*v.x+v.z*v.z)
    if span<1e-8 then return rot(v.y>0 and 180 or 0) end
    local axis=Vec3(-v.z/span,0,v.x/span)
    return Quat.AngleAxis(math.deg(math.atan(span,-v.y)),axis)
end
local function dot(a,b) return a.x*b.x+a.y*b.y+a.z*b.z end
local function elbow(delta,side)
    local d=math.max(.0001,math.sqrt(dot(delta,delta)))
    local forward=delta*(1/d)
    local bend=Vec3(-.25,-1,.46*side)
    bend=bend-forward*dot(bend,forward)
    if dot(bend,bend)<1e-9 then
        bend=Vec3(1,0,0)-forward*forward.x
    end
    local a,b=.315,.325
    local along=clamp((a*a-b*b+d*d)/(2*d),-a,a)
    return forward*along+bend*math.sqrt(math.max(0,a*a-along*along)/dot(bend,bend))
end

-- The player's root and all driven part transforms are in the same rest frame.
function self:rider(s)
    local doll=self.doll
    local ride=s.mounted
    local facing=ride and s.yaw or s.facing
    local q=yaw(facing)
    local hip=Vec3(s.px,.852,s.pz)
    local hop=1-s.mounting
    local h=clamp((hop-.18)/.64,0,1)
    local lift=h*h*(3-2*h)
    local leap=math.sin(hop*math.pi)
    local fit=self.spec.frame.fit or {}
    local seat=fit.hip or self.spec.seat
    local function socket(part,pt)
        local o=self.rig.bodies[part.id]
        local localPoint=o.localPos+o.localRot*(point(pt)-point(part.pivot))
        return yaw(-s.yaw)*(localPoint-Vec3(s.x,0,s.z))-point(seat)
    end
    if ride then
        -- Move alongside the saddle before crossing the frame. Tuck both legs
        -- above the crossbar and lower the trailing boot past the seat stays.
        local target=Vec3(s.x,0,s.z)+q*point(seat)
        local approach=clamp((hop-.07)/.49,0,1)
        local origin=Vec3(s.lx,.852,s.lz)
        local forward=q*Vec3(1,0,0)
        local lead=dot(target-origin,forward)*(approach*approach*(3-2*approach)-lift)
        hip=Vec3.Lerp(origin,target,lift)+forward*lead+Y*(leap*.525)
    end
    local function pose(name,offset,angle,orientation)
        local o=doll[name]
        if self.onClient then o.receiveTransform=false end
        o.localPos=hip+q*offset
        o.localRot=q*(orientation or rot(angle))
    end
    local lean=ride and -22*lift-22*leap or 0
    pose("pilot",Vec3(0,0,0),lean)
    local phase=-s.travelled/.84+.736
    for _,side in ipairs({-1,1}) do
        local id=side==1 and "r" or "l"
        local ax,ay=.212*side*math.sin(s.step),-.762+.12*math.max(0,side*math.cos(s.step)-.11)
        local z=side*.101
        if ride then
            local x,y,w=-.095-seat[1]+.158*math.cos(phase)*side,
                .431-seat[2]+.158*math.sin(phase)*side,.154*side
            if fit.feet then
                local foot=fit.feet[id]
                local at=socket(foot.body or fit.feet,foot.at)
                local box=foot.support
                local a=foot.body and 0 or s.travelled/.84
                local rise=math.abs(math.sin(a))*box[1]+math.abs(math.cos(a))*box[2]+box[3]
                x,y,w=at.x-.024,at.y+.092+rise,at.z
            end
            local kick=math.sin(math.pi*clamp((hop-.72)/.28,0,1))
            ax=x*lift+.067*leap*leap+.126*kick*kick*clamp((.108-x)/.112,0,1)
            ay=y*lift-.762*(1-lift)+.484*leap
            z=w*lift+z*(1-lift)
        end
        local length=math.max(.001,math.sqrt(ax*ax+ay*ay))
        local spread=math.sqrt(math.max(0,.40^2-length^2*.25))
        local kx,ky=ax*.5-ay/length*spread,ay*.5+ax/length*spread
        pose("thigh"..id,Vec3(0,0,z),math.deg(math.atan(kx,-ky)))
        pose("shin"..id,Vec3(kx,ky,z),math.deg(math.atan(ax-kx,ky-ay)))
        pose("boot"..id,Vec3(ax,ay,z),0)
        local upper=rot(lean)*Vec3(0,.41,side*.206)
        local reach=rot(-16*side*math.sin(s.step))*Vec3(.121,-.592,0)
        if ride then
            local grip=fit.hands and socket(fit.hands,fit.hands[id])
                       or Vec3(.3,1.08,.21*side)-point(seat)
            reach=reach*(1-lift)+(grip+Y*.07-upper)*lift
        end
        local bent=elbow(reach,side)
        pose("arm"..id,upper,0,aim(bent))
        pose("forearm"..id,upper+bent,0,aim(reach-bent))
    end
end

function self:frame(s)
    local size=Client:GetViewportSize()
    local aspect=size.x/math.max(size.y,1)
    local base=self.net.base
    local frame=self.spec.frame
    local walking=not s.mounted and s.step>0
    local focus=point(frame.focus)+Vec3(s.x,0,s.z)
    local angle,dist,elevation=-2.03,frame.distances[1][2],frame.elevation
    local prev=frame.distances[1]
    for i=2,#frame.distances do
        local nextSize=frame.distances[i]
        local mix=clamp((aspect-prev[1])/(nextSize[1]-prev[1]),0,1)
        dist=prev[2]+mix*(nextSize[2]-prev[2])
        if aspect<=nextSize[1] then break end
        prev=nextSize
    end
    if self.view==2 then
        focus=Vec3(s.px,.56,s.pz)
        angle,dist,elevation=-1.75,7.8,1.02
    elseif s.mounted or walking then
        focus=Vec3(s.px,.84,s.pz)
        angle,dist,elevation=s.mounted and (s.yaw-.49) or 0,3.98,.295
    end
    local a=angle+self.pan
    local e=clamp(elevation+self.tilt,.035,1.44)
    local forward=Vec3(math.cos(a)*math.cos(e),-math.sin(e),math.sin(a)*math.cos(e))
    self.camera.obj.pos=base+focus-forward*dist
    self.camera.obj.rot=Quat.LookAt(forward)
    self.aim=a
end

-- Only the test scene shows a legend. The standalone object never takes over UI.
function self:hint(s,active)
    if not UI or not ED or not ED.RootPanel then return end
    local mobile=Client:IsMobile()
    if not self.hud then
        self.hud=ED.RootPanel({name="Workshop Guide "..self.obj.id,
            posType="fixed",relativeTo="viewport",pos=Vec2(0,0),size=Vec2(100,100),
            sizing="%",gap=Vec2(0,0),mp=0,bgFrame=false,bgColor=Color(0,0,0,0),
            enableShadow=false,noInput=true})
        self.hud.stayOnBottom=true
        self.gap=UI:AddPanel(self.hud):Set({sizingX="%",sizingY="px",size=Vec2(100,10),
            mp=0,endLine=true,bgFrame=false,bgColor=Color(0,0,0,0)})
        self.text=UI:AddLabel(self.hud):Set({text=" ",sizingX="%",sizingY="px",size=Vec2(100,29),
            mp=0,textAlign=Vec2(.5,.5),fontBold=true,textColor=Color(1,.98,.89,1),
            outline=true,outlineWidth=3,outlineColor=Color(.04,.08,.105,1),fontSize=mobile and .78 or .87})
    end
    self.hud.visible=active
    local screen=Client:GetViewportSize()/UI:GetUIScale()
    local top=math.max(0,math.floor(mobile and (screen.x<screen.y and 72 or 13) or screen.y-56))
    if self.top~=top then self.top=top self.gap.size=Vec2(100,top) end
    local near=(s.px-s.x)^2+(s.pz-s.z)^2<=2.15^2
    local cue="@@CUE@@"
    local use="Switch on"
    if not near then use="Move closer"
    elseif s.mode=="ride" then
        use=not s.mounted and "Ride" or (s.speed>.38 and "Brake to step off" or "Step off")
    elseif s.mode=="spring" then use=s.pressed and "Release" or "Hold"
    elseif s.mode=="latch" then use=s.running and "Close" or "Open"
    elseif s.mode=="index" then use=s.running and "Turning" or "Next  ("..tostring(s.slot+1).."/4)"
    elseif s.running then use="Switch off" end
    local rate=math.floor(s.speed*3.6+.5)
    local text=mobile and use or "E  "..use.."     J  "..cue.."     O  View     R  Reset"
    if mobile and s.mounted and s.speed<=.38 then text="Tap Ride to step off" end
    if not mobile then text="WASD  "..(s.mounted and "Steer     Space  Brake" or "Walk").."     "..text end
    if s.mounted then text=rate.." km/h    "..text end
    if self.caption~=text then self.caption=text self.text.text=text end
end

function self:Update(dt)
    if not self.enabled or not self:connect() then return end
    if self.onServer then
        self.age=self.age+dt
        if self.age>.48 then
            self.forward,self.turn=0,0
            if self.wasHeld then self.rig:interact("use",false) self.wasHeld=false end
            if self.wasBraking then self.rig:interact("brake",false) self.wasBraking=false end
        end
        if not Server:GetClients()[1] and self.rig.use.s.mounted then self.rig.use:reset() end
        local s=self.rig:drive(dt,self.forward,self.turn,self.heading,10.2)
        self:rider(s)
        return
    end
    local s=self.rig.view
    if not s then return end
    self:rider(s)
    local a=Services.actions
    local active=not editor:inEditMode()
    self.touch:setEnabled(active)
    local reset,cue=false,false
    if active then
        local look=a.look:value()
        self.pan=(self.pan+math.rad(look.x)+math.pi*3)%(math.pi*2)-math.pi
        self.tilt=clamp(self.tilt+math.rad(look.y),-.6,1)
        if a.mfView:down() then self.view=self.view==2 and 0 or 2 self.pan,self.tilt=0,0 end
        if a.mfHome:down() then self.view,self.pan,self.tilt=0,0,0 reset=true end
        cue=a.mfCue:down()
    end
    self:frame(s)
    self:hint(s,active)
    self.timer=self.timer+dt
    local move=a.move:value()
    local hold=active and a.mfUse:held()
    local stop=active and @@RIDE@@ and a.mfStop:held()
    if self.timer>=.055 or reset or cue or self.hold~=hold or self.stop~=stop then
        local angle=self.view==2 and self.aim or self.pan
        self:RPC("command",active and move.y or 0,active and move.x or 0,angle,hold,stop,cue,reset)
        self.timer,self.hold,self.stop=0,hold,stop
    end
end

function self:OnActivate() self:setup() end
function self:OnDeactivate()
    if not self.enabled then return end
    self.enabled=false
    if self.hud then self.hud.visible=false end
    if Services and Services.actions then
        for _,b in ipairs(self.buttons) do Services.actions:remove(b[1]) end
    end
    -- The editor owns camera teardown while switching scenes.
end
function self:Detach() self:OnDeactivate() end
return self
