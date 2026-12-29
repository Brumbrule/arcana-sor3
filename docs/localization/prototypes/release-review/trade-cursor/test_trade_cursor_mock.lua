-- Runs without a ROM or emulator; models Mesen callback dispatch and raw WRAM.
local path=arg[1] or "audit_test33_trade_cursor.lua"
local function setup(hash,badmap)
  local c,e,l,mem={}, {}, {}, {}
  local function map(a) return math.floor(a/0x10000)%0x40*0x8000+a%0x8000 end
  _G.emu={
    memType={snesPrgRom=14,snesMemory=0,snesWorkRam=15},
    cpuType={snes=0},callbackType={read=0,exec=2},
    eventType={endFrame=3,stateLoaded=7,reset=4,scriptEnded=5},
    getRomInfo=function() return {fileSha1Hash=hash} end,
    convertAddress=function(a,mt,cpu)
      assert(mt==0 and cpu==0)
      return {address=map(a)+(badmap and 1 or 0),memType=14}
    end,
    addMemoryCallback=function(f,k,lo,hi,cpu,mt)
      assert(cpu==0 and mt==14 and lo==hi)
      c[#c+1]={f,k,lo}
    end,
    addEventCallback=function(f,k) e[k]=f end,
    read16=function(a,mt) assert(mt==15); return mem[a] or 0 end,
    log=function(s) l[#l+1]=s end
  }
  local function send(a,k)
    for _,v in ipairs(c) do
      if v[2]==k and v[3]==map(a) then
        assert(select("#",v[1](a,0))==0,"no bus mutation")
      end
    end
  end
  return c,e,l,mem,send
end
local function count(l,s)
  local n=0
  for _,v in ipairs(l) do if v:find(s,1,true) then n=n+1 end end
  return n
end
for _,h in ipairs({"dddfa454868175fb35dc10fb46ee2d0f2d01fbb6","4e5e685a3a69aab92e2136f5adc135912f9d3f09"}) do
  local c,e,l,mem,send=setup(h:upper(),false); dofile(path)
  assert(#c==13 and count(l,"TC_INIT")==1)
  -- Unrelated markers outside capture ignored.
  send(0x83C150,0); assert(#l==1)
  -- Attempt without success (e.g. refusal) does not start capture.
  send(0x83D6D0,2); assert(count(l,"TC_START")==0)
  -- Successful item trade, including alias and repeated event read.
  mem[0x103F]=2; mem[0x188D]=2; mem[0x71D]=0x66
  send(0x83D6D0,2); send(0x03C696,0); send(0x83C696,0)
  assert(count(l,"TC_START")==1 and count(l,"reason=success_event selected=0002 abs=0000 row=0002")==1)
  send(0x83C69D,0); send(0x83C6CB,0)
  local n=#l
  for i=1,10 do e[3]() end
  assert(#l==n)
  -- A changed object is logged in a frame snapshot, even outside selected offset.
  mem[0x71F]=0xBF; mem[0xA7F]=1
  e[3](); e[3]()
  assert(count(l,"reason=frame")==1 and count(l,"04:0000,0001,0000,00BF")>=1)
  send(0x83C13C,0); send(0x83C13F,0); send(0x83C150,0); send(0x83C157,0); send(0x83C15E,0)
  assert(count(l,"reason=main_input")==1)
  for i=1,180 do e[3]() end
  assert(count(l,"reason=window_complete")==1 and count(l,"main_seen=true")==1)
  -- Equipment path, detail cap, reset/loads, termination.
  send(0x83D5FE,2); send(0x83C3F4,0); send(0x83C400,0)
  for i=1,300 do mem[0xA7B]=i; e[3]() end
  assert(count(l,"reason=frame")==121)
  send(0x83C42E,0); e[7]()
  assert(count(l,"reason=state_loaded")==1 and count(l,"suppressed=30")>=1)
  send(0x83C696,0); e[4](); assert(count(l,"reason=reset")==1)
  e[5](); assert(count(l,"successes=3 errors=0")==1)
end
local c,e,l=setup("wrong",false); assert(not pcall(dofile,path) and #c==0)
c,e,l=setup("dddfa454868175fb35dc10fb46ee2d0f2d01fbb6",true); assert(not pcall(dofile,path) and #c==0)
print("PASS: both Test33 hashes, marker registration, mirror, refusal, bounded capture, object deltas, phase resets, stop/load/reset, fail-closed, no mutation.")
