-- Which zero-page bytes are read or written while the game idles in our per-frame hook?
local seen={}
emu.addMemoryCallback(function(a) if POLL>=3460 then seen[a]=true end end, emu.callbackType.write, 0x0000, 0x00FF)
emu.addMemoryCallback(function(a) if POLL>=3460 then seen[a]=true end end, emu.callbackType.read, 0x0000, 0x00FF)
local execs=0
emu.addMemoryCallback(function() if POLL>=3460 then execs=execs+1 end end, emu.callbackType.exec, 0x06FC, 0x06FC)
emu.addEventCallback(function()
  if POLL==4960 then
    local t={} for a=0,255 do if not seen[a] then t[#t+1]=string.format("%02X",a) end end
    OUT:write("execs=",execs," free: ",table.concat(t," ")) finish()
  end
end, emu.eventType.endFrame)
