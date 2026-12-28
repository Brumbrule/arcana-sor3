-- Run in ordinary Lua 5.3+ or texlua. No ROM file is needed.
-- Simulates the documented dispatcher contract, not the emulator itself.
local audit = arg[1] or "audit_test32b_late_mesen.lua"
local function setup(hash, badmap)
  local callbacks, events, log = {}, {}, {}
  local function map(a)
    local bank, word = math.floor(a / 0x10000), a % 0x10000
    if bank == 0x7E or bank == 0x7F or
        (word < 0x8000 and (bank % 0x80 < 0x40 or bank % 0x80 >= 0x70)) then return nil end
    return (bank % 0x40) * 0x8000 + word % 0x8000
  end
  _G.emu = {
    memType={snesPrgRom=14, snesMemory=0, snesWorkRam=15},
    cpuType={snes=0}, callbackType={read=0, exec=2},
    eventType={endFrame=3, stateLoaded=7, reset=4, scriptEnded=5},
    getRomInfo=function() return {fileSha1Hash=hash} end,
    convertAddress=function(a,mt,cpu)
      assert(mt==0 and cpu==0)
      local p=map(a)
      if p then return {address=p+(badmap and 1 or 0),memType=14} end
    end,
    addMemoryCallback=function(f,k,lo,hi,cpu,mt)
      assert(cpu==0 and mt==14 and lo<=hi)
      callbacks[#callbacks+1]={f,k,lo,hi}
    end,
    addEventCallback=function(f,e) assert(not events[e]); events[e]=f end,
    read16=function(a,mt) assert(mt==15); return ({[0x137B]=60,[0x1121]=4,[0x1127]=77})[a] or 0 end,
    getState=function() return {["cpu.pc"]=0x8123,["cpu.k"]=0x87,
      ["cpu.a"]=0xAB,["cpu.dbr"]=0x85,["cpu.x"]=1,["cpu.y"]=2,["cpu.ps"]=0x30} end,
    log=function(s) log[#log+1]=s end
  }
  local function dispatch(a,k)
    local p=map(a)
    if not p then return end
    for _, c in ipairs(callbacks) do
      if c[2]==k and p>=c[3] and p<=c[4] then
        assert(select("#",c[1](a,0xA5))==0,"callback must not change read value")
      end
    end
  end
  return callbacks,events,log,dispatch
end
local hashes={"d7ae9aa73f6b7a781589a60b798ad94d3a0b790f","16e16515df68eb888692c18eaf169eaa954cf28a"}
for _, h in ipairs(hashes) do
  local c,e,l,send=setup(h:upper(),false)
  dofile(audit)
  assert(#c==18 and l[#l]:find("status=CONTROLS_INCOMPLETE",1,true))
  -- Confirm bounds and mirrors: nominal $85, low mirror $05, high $C5, low-word $45.
  send(0x85F038,0); send(0x05F08F,0); send(0xC5EE9A,0); send(0x457000,0)
  send(0x85E356,0); send(0x05E9F3,2)
  -- Outside candidate boundaries, including preserved spell records and I/O/WRAM.
  send(0x85F037,0); send(0x85F090,0); send(0x85EE99,0); send(0x85F001,0)
  send(0x85E355,0); send(0x85E9F4,0); send(0x85EA4C,0)
  send(0x7EF038,0); send(0x057038,0)
  -- Valid names must not count as old addresses.
  send(0x85FC20,0); send(0x88C600,0); send(0x89F2D4,0)
  for i=1,20 do send(0x85F040+i,0) end
  send(0x83F04D,2);send(0x03F263,2);send(0x87C2FB,2);send(0x87BEFA,2);send(0x87BEFA,2);send(0x87C2B2,2);send(0x87FADA,2)
  for _=1,300 do e[3]() end
  local s=l[#l]; assert(s:find("hits=26 ",1,true),s)
  assert(s:find("active=3/3",1,true) and s:find("old_cards=22/0",1,true)
    and s:find("old_items=2/0",1,true) and s:find("old_spells=1/1",1,true))
  assert(s:find("spell_record_0=1/0",1,true) and s:find("spell_records_78_81=1/0",1,true)
    and s:find("spell_flags=1/0",1,true))
  assert(s:find("fixture_begin_count=1",1,true) and s:find("fixture_done_count=1",1,true)
    and s:find("cast_announcement_ids=004D",1,true) and s:find("spell_effect_count=2",1,true)
    and s:find("gear_announcement_ids=00AB",1,true) and s:find("learning_resolver_ids=00AB",1,true))
  local details=0
  for _, line in ipairs(l) do
    if line:find("CAD_HIT range=old_cards",1,true) then details=details+1 end
    if line:find("CAD_HIT",1,true) then assert(line:find("cpu_context=878123",1,true),line) end
  end
  assert(details==12)
  e[7](); e[4](); e[5]()
  assert(l[#l]:find("resets=1 loads=1",1,true))
end
local c,e,l,send=setup(hashes[1],false)
dofile(audit)
send(0x85FC20,0); send(0x88C600,0); send(0x89F2D4,0)
for _=1,300 do e[3]() end
assert(l[#l]:find("status=NO_HIT_SO_FAR",1,true))
assert(l[#l]:find("hits=0 active=3/3",1,true))
c,e,l=setup("wrong",false)
assert(not pcall(dofile,audit) and #c==0 and l[1]:find("CAD_REFUSED",1,true))
c,e,l=setup(hashes[1],true)
assert(not pcall(dofile,audit) and #c==0)
print("PASS: both hashes, 18 callbacks, actual-handler ID marker simulation, boundaries, mirrors, protected ranges, controls, counts, detail cap, reset/load, no mutation and fail-closed.")
