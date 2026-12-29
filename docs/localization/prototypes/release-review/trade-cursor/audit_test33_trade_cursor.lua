-- Test33 focused, read-only Mesen 2.1.1 trace of successful Trade and return.
-- This does not alter game state or infer on-screen appearance from WRAM.
local variants = {
  ["dddfa454868175fb35dc10fb46ee2d0f2d01fbb6"]="normal",
  ["4e5e685a3a69aab92e2136f5adc135912f9d3f09"]="item-chests"
}
local sha=tostring(emu.getRomInfo().fileSha1Hash):lower()
assert(variants[sha],"Select exact Test33 normal or CoffresObjets")
local ROM=assert(emu.memType.snesPrgRom)
local BUS=assert(emu.memType.snesMemory)
local WRAM=assert(emu.memType.snesWorkRam)
local CPU=assert(emu.cpuType.snes)
local READ=assert(emu.callbackType.read)
local EXEC=assert(emu.callbackType.exec)
local function off(a) return math.floor(a/0x10000)%0x40*0x8000+a%0x8000 end
local function mapped(a)
  local p=emu.convertAddress(a,BUS,CPU)
  return p and p.memType==ROM and p.address or nil
end
local function w(a) return emu.read16(a,WRAM) end
local function hx(v) return string.format("%04X",v) end
local frame,serial,attempts,errors=0,0,0,0
local active=nil
local function log(s) emu.log("TC_"..s) end
-- Native parallel arrays have 18 word slots, each offset $00..$22.
-- Script index is a raw field, not a proof of sprite identity or visibility.
local function selection()
  return string.format("selected=%04X abs=%04X row=%04X col=%04X cols=%04X rows=%04X count=%04X pagevar=%04X",
    w(0x103F),w(0x1885),w(0x188D),w(0x188B),w(0x1887),w(0x1889),w(0x1883),w(0x188F))
end
local function objects()
  local t={}
  for i=0,0x22,2 do
    -- format: offset:script,frame,x,y,xmirror,ymirror,var0
    t[i]=string.format("%02X:%04X,%04X,%04X,%04X,%04X,%04X,%04X",
      i,w(0x6D3+i),w(0xA7B+i),w(0x6F7+i),w(0x71B+i),
      w(0x787+i),w(0x7AB+i),w(0x9A3+i))
  end
  return t
end
local function prefix(kind)
  return kind.." id="..active.id.." frame="..frame.." phase="..active.phase
end
local function snapshot(reason,force)
  local sel=selection()
  local now=objects()
  local changed={}
  for i=0,0x22,2 do
    if force or not active.prev or active.prev[i]~=now[i] then changed[#changed+1]=now[i] end
  end
  if not force and sel==active.lastSel and #changed==0 then return end
  if not force and active.phaseDetails>=120 then
    active.suppressed=active.suppressed+1
    active.prev,active.lastSel=now,sel
    return
  end
  if not force then active.phaseDetails=active.phaseDetails+1; active.details=active.details+1 end
  log(prefix("STATE").." reason="..reason.." "..sel)
  -- Split large snapshots so individual console lines stay short.
  for i=1,#changed,6 do
    log(prefix("OBJECTS").." "..table.concat(changed," ",i,math.min(i+5,#changed)))
  end
  active.prev,active.lastSel=now,sel
end
local function finish(reason)
  if not active then return end
  log(prefix("END").." reason="..reason.." attempts="..attempts..
    " samples="..active.details.." suppressed="..active.suppressed..
    " main_seen="..tostring(active.mainSeen).." errors="..errors)
  active=nil
end
local function start(kind)
  if active and active.start==frame and active.kind==kind then return end
  finish("next_success")
  serial=serial+1
  active={id=serial,kind=kind,start=frame,phase=kind,deadline=frame+1800,
    details=0,phaseDetails=0,suppressed=0,mainSeen=false,seen={}}
  log(prefix("START"))
  snapshot("success_event",true)
end
local function mark(name)
  if not active or active.seen[name] then return end
  active.seen[name]=true
  active.phase=name
  active.phaseDetails=0
  -- Pauses can last before the main prompt; rearm after each new phase.
  active.deadline=frame+(name=="main_input" and 180 or 1800)
  if name=="main_input" then active.mainSeen=true end
  snapshot(name,true)
end
-- READ markers refer to interpreted event bytes, not CPU instruction executions.
-- Success branches and common return verified in both exact Test33 images.
local markers={
  {"equipment_attempt",0x83D5FE,EXEC}, {"item_attempt",0x83D6D0,EXEC},
  {"equipment_success",0x83C3F4,READ},{"item_success",0x83C696,READ},
  {"equipment_spawn",0x83C400,READ},{"item_spawn",0x83C69D,READ},
  {"equipment_thanks",0x83C42E,READ},{"item_thanks",0x83C6CB,READ},
  {"main_wait",0x83C13C,READ},{"main_money",0x83C13F,READ},
  {"main_setup",0x83C150,READ},{"main_cursor",0x83C157,READ},
  {"main_input",0x83C15E,READ}
}
for _,m in ipairs(markers) do
  assert(mapped(m[2])==off(m[2]) and mapped(m[2]-0x800000)==off(m[2]),"Unexpected ROM mapping")
end
for _,m in ipairs(markers) do
  local name,addr,kind=m[1],m[2],m[3]
  local p=off(addr)
  emu.addMemoryCallback(function(a,_)
    if mapped(a)~=p then errors=errors+1; log("MAPPING_ERROR "..name); return end
    if name:find("_attempt",1,true) then
      finish("next_attempt")
      attempts=attempts+1
      log("ATTEMPT kind="..name.." frame="..frame.." "..selection())
    elseif name:find("_success",1,true) then
      start(name)
    else
      mark(name)
    end
  end,kind,p,p,CPU,ROM)
end
emu.addEventCallback(function()
  frame=frame+1
  if active then
    -- Snapshots at event boundaries plus every other completed frame.
    if frame%2==0 then snapshot("frame",false) end
    if frame>=active.deadline then finish("window_complete") end
  end
end,emu.eventType.endFrame)
emu.addEventCallback(function() finish("state_loaded") end,emu.eventType.stateLoaded)
emu.addEventCallback(function() finish("reset") end,emu.eventType.reset)
emu.addEventCallback(function()
  finish("script_ended")
  log("SUMMARY frames="..frame.." attempts="..attempts.." successes="..serial.." errors="..errors)
end,emu.eventType.scriptEnded)
log("INIT sha1="..sha.." variant="..variants[sha].." version=1.0 mode=read_only; objects=offset:script,frame,x,y,xmirror,ymirror,var0")
