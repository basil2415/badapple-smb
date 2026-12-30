-- Prepended (after the movie table M) to every script. Input poll n gets movie line n (0-based) + 1.
local names={'right','left','down','up','start','select','b','a'}
local function pad(m) local t={} for i=1,8 do t[names[i]]=(m & (1<<(i-1)))~=0 end return t end
OUT=assert(io.open(os.getenv("BA_OUT"),"wb"))
-- The Mesen window starts the ROM a few frames before it loads the script (headless does not),
-- so count from the console's frame number. The movie presses nothing that early.
POLL=emu.getState()["frameCount"]-1
assert(POLL<30, "script loaded too late to stay in step: reload the ROM")
emu.addEventCallback(function()
  POLL=POLL+1
  local m=M[POLL+2] or {0,0}
  emu.setInput(pad(m[1]),0,0) emu.setInput(pad(m[2]),0,1)
end, emu.eventType.inputPolled)
function r(a) return emu.read(a,emu.memType.nesDebug) end
-- emu.stop is ignored inside memory callbacks, so stop at the next end of frame.
local STOP
function finish(code) if not STOP then STOP=code or 0 OUT:close() end end
emu.addEventCallback(function() if STOP then emu.stop(STOP) end end, emu.eventType.endFrame)
-- A script that has not finished well after the movie ended is stuck.
emu.addEventCallback(function() if POLL>#M+600 then finish(4) end end, emu.eventType.endFrame)
