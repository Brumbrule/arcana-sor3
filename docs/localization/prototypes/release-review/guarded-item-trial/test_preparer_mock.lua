-- Lua runtime contract test, not a live Mesen/SNES run.
local path=arg[1] or "preparer_test38_mesen.lua"
local expected=dofile(arg[2] or "expected_map.lua")
local hashes={"24ca094de4207a8b62ff8966e78c5764339a157f","d5c4e7cdd23b12d5e78a0ac5da6b6cedb6fc4495"}
local function setup(hash,level,area,party,badmap,fail)
  local ram,log,cb,attempts={},{},nil,0
  for i=0,0xFFFF do ram[i]=(i*109+0x1234)%65536 end
  ram[0x137B]=level;ram[0x1573]=area
  for i,v in ipairs(party) do ram[0x155B+2*(i-1)]=v end
  local baseline={}
  for k,v in pairs(ram) do baseline[k]=v end
  local writes={}
  _G.emu={
    memType={snesPrgRom=14,snesMemory=0,snesWorkRam=15},cpuType={snes=0},callbackType={exec=2},
    getRomInfo=function()return {fileSha1Hash=hash}end,
    convertAddress=function(a,m,c)
      assert(m==0 and c==0)
      if a==0x83E254 or a==0x03E254 then return {memType=14,address=0x1E254+(badmap and 1 or 0)} end
    end,
    read16=function(a,m)assert(m==15);return ram[a]end,
    write16=function(a,v,m)
      assert(m==15 and expected[a]~=nil);attempts=attempts+1
      if fail and attempts==20 then error("simulated write failure") end
      ram[a]=v;writes[a]=v
    end,
    addMemoryCallback=function(f,k,lo,hi,c,m)
      assert(k==2 and lo==0x1E254 and hi==lo and c==0 and m==14 and not cb)
      cb=f
    end,
    log=function(l)log[#log+1]=l end
  }
  local function fire(a)assert(cb);assert(select("#",cb(a or 0x83E254,0))==0)end
  return ram,baseline,writes,log,fire
end
local function count(t)local n=0;for _ in pairs(t) do n=n+1 end;return n end
local checks=0
for _,h in ipairs(hashes) do
 for _,level in ipairs({1,3,59,60}) do
  local r,b,w,l,f=setup(h,level,0,{0,1,5,9})
  dofile(path);assert(l[1]:find("BOOST_READY",1,true))
  f(0x03E254);assert(count(w)==178 and l[2]:find("BOOST_DONE",1,true))
  for a,v in pairs(r) do assert(v==(expected[a] or b[a]),string.format("addr %04x",a))end
  r[0x1323]=222;r[0x1559]=27000;r[0x1419]=0x000A
  f();assert(r[0x1323]==222 and r[0x1559]==27000 and r[0x1419]==0x000A)
  checks=checks+1
 end
 for _,t in ipairs({{0,{0,1,9,9}},{1,{0,1,5,9}},{0,{0,2,5,9}}}) do
  local r,b,w,l,f=setup(h,1,t[1],t[2]);dofile(path);f();assert(count(w)==0)
  checks=checks+1
 end
 for _,lv in ipairs({0,61,65535}) do
  local r,b,w,l,f=setup(h,lv,0,{0,1,5,9});dofile(path);f();assert(count(w)==0)
  checks=checks+1
 end
 local r,b,w,l,f=setup(h,1,0,{0,1,5,9},false,true)
 dofile(path);f();assert(l[2]:find("restored=true",1,true))
 for a,v in pairs(r) do assert(v==b[a]) end
 checks=checks+1
end
setup("wrong",1,0,{0,1,5,9});assert(not pcall(dofile,path))
setup(hashes[1],1,0,{0,1,5,9},true);assert(not pcall(dofile,path))
print("PASS "..checks.." mock cases and 2 fail-closed checks, 178-word exact map, mirrors, one-shot, rollback and no unrelated writes")
