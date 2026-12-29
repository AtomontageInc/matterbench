local dx,dz=s.px-s.x,s.pz-s.z
    local back=dx*math.cos(s.yaw)+dz*math.sin(s.yaw)<=self.spec.seat[1]+.065
    local state=s.amount>0 and s.amount<1 and (s.running and "Opening" or "Closing")
        or (s.running and "Close" or "Open")
    local use=s.mounted and (s.mounting>0 and "Gripping" or (math.abs(s.speed)>.001 and "Brake" or "Let go"))
        or (near and (back and "Push" or "Stand behind") or "Get closer")
    local text=mobile and (use.."    "..state) or
        "WASD Walk   E "..use.."    J "..state.."    Space Brake    O View    R Reset"
