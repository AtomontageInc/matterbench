if near then
        local status=s.won and (s.grant<1 and "Matched! Opening" or "Delivered! Reset to play again") or
            ("Dial "..tostring(s.selected).."    "..tostring(s.aligned).."/3 up")
        text=mobile and status or ("WASD Walk   E Turn   J Dial   O View   R Reset     "..status)
    end
