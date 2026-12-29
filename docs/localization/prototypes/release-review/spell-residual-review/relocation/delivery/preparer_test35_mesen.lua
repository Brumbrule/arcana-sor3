-- Test35 one-shot preparation. This is intentionally a WRAM-writing script,
-- separate from the read-only catalogue audit. Run only on a test save.
-- It prepares the party at the next native dungeon entrance from Galia.
local variants = {
  ["0256499b2f56a1658be9465c5eae3a5efe434a76"]="normal",
  ["be38ef5434e6e0ec68a66f815f4a6dca4c46b360"]="item-chests"
}
local sha=tostring(emu.getRomInfo().fileSha1Hash):lower()
local variant=variants[sha]
if not variant then error("BOOST_REFUSED: charge la Test35 exacte.") end
local ROM=assert(emu.memType.snesPrgRom)
local BUS=assert(emu.memType.snesMemory)
local WRAM=assert(emu.memType.snesWorkRam)
local CPU=assert(emu.cpuType.snes)
assert(type(emu.read16)=="function" and type(emu.write16)=="function",
  "BOOST_REFUSED: cette version de Mesen ne fournit pas read16/write16.")
local HOOK=0x83E254
local PHYS=0x1E254
local function mapped(a)
  local p=emu.convertAddress(a,BUS,CPU)
  return p and p.memType==ROM and p.address==PHYS
end
assert(mapped(HOOK) and mapped(HOOK-0x800000),"BOOST_REFUSED: mapping inattendu.")
-- Pinned Test35 inputs, native progression lists. Only legitimate learned IDs.
local assignments={}
local function apply(value,addresses)
  for _,a in ipairs(addresses) do assignments[a]=value end
end
local function clear(base,n,value)
  for i=0,n-1 do assignments[base+2*i]=value end
end
clear(0x1419,32,0xFF00)
local spells={
  {0x1459,{0x21,0x38,0x4B,0x34,0x4D,0x4C,0x22,0x31,0x3D,0x18,0x1B,0x1A,0x19}},
  {0x1499,{0x43,0x01,0x3F,0x02,0x28,0x03,0x25}},
  {0x14D9,{0x20,0x2D,0x3E,0x0D,0x0E,0x11,0x24,0x15,0x21,0x39,0x16,0x17}}
}
for _,s in ipairs(spells) do
  clear(s[1],32,0)
  for i,id in ipairs(s[2]) do
    assert(id>=1 and id<=77)
    assignments[s[1]+2*(i-1)]=id
  end
end
for _,base in ipairs({0x1223,0x123B,0x1253,0x126B}) do clear(base,3,255) end
for _,base in ipairs({0x12F3,0x130B,0x1323,0x133B,0x1393,0x139B}) do clear(base,3,999) end
apply(999,{0x1353,0x135B})
clear(0x1363,3,0xFFFF)
clear(0x137B,3,60)
-- Same high-end loadout as the previously tested late-audit fixture.
-- Deliberately replaces equipment (including the equipment bag).
apply(0x000F,{0x1283,0x1419})
apply(0x003A,{0x129B,0x141B})
apply(0x005A,{0x12B3,0x141D})
apply(0x051D,{0x1287,0x141F})
apply(0x0541,{0x129F,0x1421})
apply(0x0560,{0x12B7,0x1423})
apply(0,{0x1285,0x129D,0x12B5,0x12CB,0x12CD,0x12CF})

local ordered={}
for a,v in pairs(assignments) do
  assert(type(a)=="number" and a>=0x1223 and a+1<=0x1518)
  assert(not (a>=0x13A9 and a<0x1419),"GP/cards/items forbidden")
  assert(v>=0 and v<=65535)
  ordered[#ordered+1]=a
end
table.sort(ordered)
assert(#ordered==178)
local function read(a) return emu.read16(a,WRAM) end
local function write(a,v) emu.write16(a,v,WRAM) end
local armed=true
local skipped=0
local function prepare(a,_)
  if not armed then return end
  if not mapped(a) then
    armed=false
    emu.log("BOOST_REFUSED: mapping du callback inattendu.")
    return
  end
  if read(0x1573)~=0 or read(0x155B)~=0 or read(0x155D)~=1
      or read(0x155F)~=5 or read(0x1561)~=9 then
    skipped=skipped+1
    if skipped<=3 then emu.log("BOOST_WAIT: retour a Galia / equipe initiale requis.") end
    return
  end
  local level=read(0x137B)
  if level<1 or level>60 then
    armed=false
    emu.log("BOOST_REFUSED: niveau inattendu; aucun changement.")
    return
  end
  -- Disarm before writing. Resets, menu changes and later entries do not
  -- repeat this preparation. Restarting the script explicitly arms it again.
  armed=false
  local snapshot={}
  for _,p in ipairs(ordered) do snapshot[p]=read(p) end
  local ok,err=pcall(function()
    for _,p in ipairs(ordered) do write(p,assignments[p]) end
    for _,p in ipairs(ordered) do
      assert(read(p)==assignments[p],string.format("verification WRAM $%04X",p))
    end
  end)
  if not ok then
    local restored=pcall(function()
      for _,p in ipairs(ordered) do write(p,snapshot[p]) end
      for _,p in ipairs(ordered) do assert(read(p)==snapshot[p]) end
    end)
    emu.log("BOOST_ERROR restored="..tostring(restored).." "..tostring(err)..
      " ; recharge la sauvegarde de secours avant de poursuivre.")
    return
  end
  emu.log("BOOST_DONE variant="..variant.." level=60 hp_mp=999 spells=13/7/12 words=178 once=true")
  emu.log("Stoppe ce script puis charge audit_test35_mesen.lua. Aucun reset automatique.")
end
emu.addMemoryCallback(prepare,emu.callbackType.exec,PHYS,PHYS,CPU,ROM)
emu.log("BOOST_READY variant="..variant.." : quitte Galia vers le premier donjon.")
