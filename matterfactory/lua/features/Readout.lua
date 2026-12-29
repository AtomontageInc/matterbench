if near and s.verdict and s.verdict~=0 then
        local result=s.verdict==1 and "Match!" or "Miss"
        text=result.."  "..s.wins.."/"..s.attempts.."    "..text
    end
