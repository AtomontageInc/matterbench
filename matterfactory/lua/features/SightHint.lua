if near then
        local status=tostring(s.found).."/3 stars  "..math.floor(.5+48*s.az).." deg  Up "..math.floor(.5+36*s.el)
        if s.won then status=s.grant<1 and "3/3 stars! Launching" or "Survey complete! Reset to play again" end
        text=mobile and status or ("WASD Walk   E Pan   J Tilt   O Scope / View   R Reset     "..status)
    end
