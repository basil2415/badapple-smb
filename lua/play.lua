-- Answer controller reads from $BA_STREAM once our own code is running (first exec at $0010).
local f=assert(io.open(os.getenv("BA_STREAM"),"rb"))
STREAM=f:read("a") f:close()
POS=0
local armed=false
emu.addMemoryCallback(function() armed=true end, emu.callbackType.exec, 0x0010, 0x0010)
emu.addMemoryCallback(function(a,v)
  if not armed then return end
  POS=POS+1
  local b=STREAM:byte(POS)
  if not b then finish(3) return end
  return (v & 0xFC) | b
end, emu.callbackType.read, 0x4016, 0x4017)
