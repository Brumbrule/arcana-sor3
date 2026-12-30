-- Test38 read-only dynamic catalogue audit for Mesen 2.1.1 (SNES).
-- No ROM bytes are written, no cheats, no file/OS access, no ROM assets logged.
-- Public fields in the log are counts, addresses, register context, ROM hash.
local VERSION = "1.6-card-item-trial"
local variants = {
  ["24ca094de4207a8b62ff8966e78c5764339a157f"] = "normal",
  ["d5c4e7cdd23b12d5e78a0ac5da6b6cedb6fc4495"] = "item-chests"
}
local ROM = assert(emu.memType.snesPrgRom, "Mesen SNES physical ROM memory unavailable")
local BUS = assert(emu.memType.snesMemory, "Mesen SNES CPU memory unavailable")
local CPU = assert(emu.cpuType.snes, "Mesen SNES CPU unavailable")
local READ = assert(emu.callbackType.read)
local EXEC = assert(emu.callbackType.exec)
local info = emu.getRomInfo()
local sha = tostring(info.fileSha1Hash):lower()
local variant = variants[sha]
if not variant then
  emu.log("CAD_REFUSED sha1=" .. sha .. " reason=not_exact_Test38")
  error("Select the exact normal or item-chest Test38 ROM, then restart this script.")
end

local function offset(a)
  return math.floor(a / 0x10000) % 0x40 * 0x8000 + a % 0x8000
end
local function hex(v, width)
  return type(v) == "number" and string.format("%0" .. width .. "X", v) or "NA"
end

-- Bounds are inclusive. Current controls are actual canonical populated pools.
-- Protected records and flags are positive observations, never candidate hits.
local ranges = {
  {name="old_cards", first=0x85F038, last=0x85F08F, candidate=true},
  {name="old_items", first=0x85EE9A, last=0x85F000, candidate=true},
  {name="old_spells", first=0x85E356, last=0x85E9F3, candidate=true},
  {name="new_cards", first=0x85FC20, last=0x85FC9D, control=true},
  {name="new_items", first=0x88C600, last=0x88C7DB, control=true},
  {name="new_spells", first=0x89F2D5, last=0x89F8A2, control=true},
  {name="credits_terminator", first=0x89F2D4, last=0x89F2D4},
  {name="spell_record_0", first=0x85E340, last=0x85E355},
  {name="spell_records_78_81", first=0x85E9F4, last=0x85EA4B},
  {name="spell_flags", first=0x85EA4C, last=0x85EA9D}
}
local frames, resets, loads, mappingErrors = 0, 0, 0, 0
local SUMMARY_FRAMES, MAX_DETAILS = 300, 12
local PILOT_LO, PILOT_HI = offset(0x85F038), offset(0x85F08F)
local pilotReads, pilotExecs = 0, 0
local EXT_LO=offset(0x85F058)
local extReads, extExecs = 0, 0
local ITEM_LO, ITEM_HI=offset(0x85EE9A),offset(0x85F000)
local itemReads, itemExecs=0,0
local function actualOffset(a)
  local p = emu.convertAddress(a, BUS, CPU)
  if p and p.memType == ROM then return p.address end
end

-- Fail closed if the loaded emulator gives an unexpected mapping.
for _, r in ipairs(ranges) do
  r.lo, r.hi = offset(r.first), offset(r.last)
  for _, a in ipairs({r.first, r.last, r.first - 0x800000, r.last - 0x800000}) do
    assert(actualOffset(a) == offset(a), "Unexpected LoROM mapping at $" .. hex(a, 6))
  end
  r.reads, r.execs, r.details = 0, 0, 0
  r.seen = {}
end

-- Callback arguments are CPU bus addresses even for physical-ROM registrations.
-- Mesen maps mirrors itself before deciding whether to dispatch a callback.
-- Returning no value is intentional (integer return values can alter bus data).
local function observe(r, kind, a)
  if kind == "read" then r.reads = r.reads + 1 else r.execs = r.execs + 1 end
  -- Nested pilot counters are a subset of old_cards, not additional hits.
  -- First pilot access is flagged independently of the ordinary detail cap.
  if r.name == "old_cards" then
    local phys = actualOffset(a)
    if phys and phys >= PILOT_LO and phys <= PILOT_HI then
      local first = pilotReads + pilotExecs == 0
      if kind == "read" then pilotReads=pilotReads+1 else pilotExecs=pilotExecs+1 end
      if first then emu.log("CAD_PILOT_HIT kind="..kind.." frame="..frames.." bus="..hex(a,6).." rom="..hex(phys,6).." ; STOP_AND_REVIEW") end
      if phys >= EXT_LO then
        local extFirst=extReads+extExecs==0
        if kind=="read" then extReads=extReads+1 else extExecs=extExecs+1 end
        if extFirst then emu.log("CAD_EXTENSION_HIT kind="..kind.." frame="..frames.." bus="..hex(a,6).." rom="..hex(phys,6).." ; STOP_AND_REVIEW") end
      end
    end
  end
  -- Item pilot is a subset of old_items; do not add it again to hits.
  if r.name == "old_items" then
    local phys=actualOffset(a)
    if phys and phys>=ITEM_LO and phys<=ITEM_HI then
      local first=itemReads+itemExecs==0
      if kind=="read" then itemReads=itemReads+1 else itemExecs=itemExecs+1 end
      if first then emu.log("CAD_ITEM_PILOT_HIT kind="..kind.." frame="..frames.." bus="..hex(a,6).." rom="..hex(phys,6).." ; STOP_AND_REVIEW") end
    end
  end
  local key = kind .. ":" .. a
  if r.details >= (r.candidate and MAX_DETAILS or 1) or r.seen[key] then return end
  r.seen[key] = true
  r.details = r.details + 1
  local phys = actualOffset(a)
  if not phys or phys < r.lo or phys > r.hi then
    mappingErrors = mappingErrors + 1
    emu.log("CAD_MAPPING_ERROR range=" .. r.name .. " bus=" .. hex(a, 6))
  end
  local s = emu.getState()
  -- During DMA, the CPU context may be unrelated to the read. PC can be
  -- advanced by the current instruction. Treat these as context, not callsites.
  local pc = s["cpu.pc"]
  local k = s["cpu.k"]
  local context = type(pc) == "number" and type(k) == "number" and k * 0x10000 + pc or nil
  emu.log(string.format(
    "CAD_%s range=%s kind=%s frame=%d bus=%s rom=%s cpu_context=%s A=%s X=%s Y=%s DBR=%s PS=%s",
    r.candidate and "HIT" or (r.control and "CONTROL" or "PROTECTED"), r.name, kind, frames,
    hex(a, 6), hex(phys, 6), hex(context, 6), hex(s["cpu.a"],4),
    hex(s["cpu.x"],4), hex(s["cpu.y"],4), hex(s["cpu.dbr"],2), hex(s["cpu.ps"],2)))
end
local function register(r)
  emu.addMemoryCallback(function(a, _) observe(r, "read", a) end, READ, r.lo, r.hi, CPU, ROM)
  if r.candidate then
    emu.addMemoryCallback(function(a, _) observe(r, "exec", a) end, EXEC, r.lo, r.hi, CPU, ROM)
  end
end

local trade = {oob=0, lookup=0}
local cast = {entry=0,canonical=0,native=0,invalid=0}
local function registerTrade(name, bus)
  local phys=offset(bus)
  assert(actualOffset(bus)==phys and actualOffset(bus-0x800000)==phys, "Trade marker mapping")
  emu.addMemoryCallback(function(a, _)
    if actualOffset(a)~=phys then
      mappingErrors=mappingErrors+1
      emu.log("CAD_MAPPING_ERROR trade="..name)
      return
    end
    trade[name]=trade[name]+1
    if trade[name]<=4 then
      local s=emu.getState()
      emu.log("CAD_TRADE kind="..name.." frame="..frames.." X="..hex(s["cpu.x"],4).." bus="..hex(a,6))
    end
  end, EXEC, phys, phys, CPU, ROM)
end
-- Separate execution markers only; never change the spell or CPU state.
local function registerCast(name, bus)
  local phys=offset(bus)
  assert(actualOffset(bus)==phys and actualOffset(bus-0x800000)==phys, "Cast marker mapping")
  emu.addMemoryCallback(function(a, _)
    if actualOffset(a)~=phys then
      mappingErrors=mappingErrors+1
      emu.log("CAD_MAPPING_ERROR cast="..name)
      return
    end
    cast[name]=cast[name]+1
    if cast[name]<=4 then
      local s=emu.getState()
      emu.log("CAD_CAST kind="..name.." frame="..frames.." A="..hex(s["cpu.a"],4).." bus="..hex(a,6))
    end
  end, EXEC, phys, phys, CPU, ROM)
end
local function report(reason)
  local chunks, hits, active = {}, 0, 0
  for _, r in ipairs(ranges) do
    chunks[#chunks+1] = r.name .. "=" .. r.reads .. "/" .. r.execs
    if r.candidate then hits = hits + r.reads + r.execs end
    if r.control and r.reads > 0 then active = active + 1 end
  end
  local status = mappingErrors > 0 and "INVALID_MAPPING" or
    (hits > 0 and "HIT_REQUIRES_REVIEW" or
    (active < 3 and "CONTROLS_INCOMPLETE" or "NO_HIT_SO_FAR"))
  emu.log("CAD_SUMMARY reason=" .. reason .. " frames=" .. frames ..
    " resets=" .. resets .. " loads=" .. loads .. " mapping_errors=" .. mappingErrors ..
    " hits=" .. hits .. " active=" .. active .. "/3 status=" .. status .. " " ..
    table.concat(chunks," ") .. " trade_oob="..trade.oob.." trade_lookup="..trade.lookup..
    " cast_entry="..cast.entry.." cast_canonical="..cast.canonical..
    " cast_native="..cast.native.." cast_invalid="..cast.invalid..
    " pilot_cards="..pilotReads.."/"..pilotExecs.." card_extension="..extReads.."/"..extExecs.." pilot_items="..itemReads.."/"..itemExecs)
end

for _, r in ipairs(ranges) do register(r) end
registerTrade("oob",0x83D872)
registerTrade("lookup",0x83D878)
registerCast("entry",0x87FD50)
registerCast("canonical",0x87FD63)
registerCast("native",0x87FD79)
registerCast("invalid",0x87FD60)
emu.addEventCallback(function()
  frames = frames + 1
  if frames % SUMMARY_FRAMES == 0 then report("periodic") end
end, emu.eventType.endFrame)
emu.addEventCallback(function()
  loads = loads + 1
  report("state_loaded")
end, emu.eventType.stateLoaded)
emu.addEventCallback(function()
  resets = resets + 1
  report("reset")
end, emu.eventType.reset)
-- Mesen may close the log with the script window; the periodic report is
-- authoritative for the last completed interval even if no end event appears.
emu.addEventCallback(function() report("script_ended") end, emu.eventType.scriptEnded)
emu.log("CAD_INIT version=" .. VERSION .. " sha1=" .. sha .. " variant=" .. variant ..
  " pilot=85F038-85F08F extension=85F058-85F08F item_pilot=85EE9A-85F000 addresses=physical_snesPrgRom counts=read/exec report_every_frames=" .. SUMMARY_FRAMES)
report("start")
