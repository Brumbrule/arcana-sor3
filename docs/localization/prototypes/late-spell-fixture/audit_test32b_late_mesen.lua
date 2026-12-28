-- Test32b LateAudit read-only dynamic catalogue audit for Mesen 2.1.1 (SNES).
-- No ROM bytes are written, no cheats, no file/OS access, no ROM assets logged.
-- Public fields in the log are counts, addresses, register context, ROM hash.
local VERSION = "2.0-late"
local variants = {
  ["d7ae9aa73f6b7a781589a60b798ad94d3a0b790f"] = "normal",
  ["16e16515df68eb888692c18eaf169eaa954cf28a"] = "item-chests"
}
local ROM = assert(emu.memType.snesPrgRom, "Mesen SNES physical ROM memory unavailable")
local BUS = assert(emu.memType.snesMemory, "Mesen SNES CPU memory unavailable")
local WRAM = assert(emu.memType.snesWorkRam, "Mesen SNES physical WRAM unavailable")
local CPU = assert(emu.cpuType.snes, "Mesen SNES CPU unavailable")
local READ = assert(emu.callbackType.read)
local EXEC = assert(emu.callbackType.exec)
local info = emu.getRomInfo()
local sha = tostring(info.fileSha1Hash):lower()
local variant = variants[sha]
if not variant then
  emu.log("CAD_REFUSED sha1=" .. sha .. " reason=not_exact_Test32b_LateAudit")
  error("Select the exact normal or item-chest Test32b LateAudit ROM, then restart this script.")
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
  {name="new_spells", first=0x89F2D4, last=0x89F8A1, control=true},
  {name="spell_record_0", first=0x85E340, last=0x85E355},
  {name="spell_records_78_81", first=0x85E9F4, last=0x85EA4B},
  {name="spell_flags", first=0x85EA4C, last=0x85EA9D}
}
local frames, resets, loads, mappingErrors = 0, 0, 0, 0
local SUMMARY_FRAMES, MAX_DETAILS = 300, 12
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

-- Targeted execution markers: observe real game handlers, not synthetic
-- candidate accesses. For the cast/effect markers the selected ID is the
-- actual native WRAM word. Gear/learning IDs are register A at their
-- respective native helper entries. These identify dispatch, not success.
local paths = {
  {name="fixture_begin", addr=0x83F04D},
  {name="fixture_done", addr=0x83F263},
  {name="cast_announcement", addr=0x87C2FB, source="spell"},
  {name="spell_effect", addr=0x87BEFA, source="spell"},
  {name="gear_announcement", addr=0x87C2B2, source="gear"},
  {name="learning_resolver", addr=0x87FADA, source="learning"},
}
for _, p in ipairs(paths) do
  assert(actualOffset(p.addr) == offset(p.addr), "Unexpected handler mapping")
  p.count, p.ids, p.seen = 0, {}, {}
end
local function handlePath(p, a)
  p.count = p.count + 1
  if not p.source then
    emu.log(string.format("CAD_PATH kind=%s frame=%d count=%d rooks_level=%d bus=%s",
      p.name, frames, p.count, emu.read16(0x137B, WRAM), hex(a,6)))
    return
  end
  local actor = emu.read16(0x1121, WRAM)
  local ident
  if p.source == "spell" then
    ident = emu.read16(0x1127, WRAM)
  else
    ident = emu.getState()["cpu.a"]
    if p.source == "gear" and type(ident) == "number" then ident = ident % 256 end
  end
  if type(ident) ~= "number" then
    mappingErrors = mappingErrors + 1
    emu.log("CAD_PATH_ERROR kind=" .. p.name .. " reason=no_id")
    return
  end
  p.ids[ident] = true
  local key = tostring(ident) .. ":" .. tostring(actor)
  if p.seen[key] then return end
  p.seen[key] = true
  emu.log(string.format("CAD_PATH kind=%s frame=%d id=%s actor_offset=%s bus=%s",
    p.name, frames, hex(ident,4), hex(actor,4), hex(a,6)))
end
local function registerPath(p)
  local at = offset(p.addr)
  emu.addMemoryCallback(function(a, _) handlePath(p, a) end, EXEC, at, at, CPU, ROM)
end
local function idList(ids)
  local list = {}
  for id, _ in pairs(ids) do list[#list+1] = id end
  table.sort(list)
  for i, id in ipairs(list) do list[i] = hex(id, 4) end
  return #list > 0 and table.concat(list, ",") or "-"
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
  for _, p in ipairs(paths) do
    chunks[#chunks+1] = p.name .. "_count=" .. p.count
    if p.source then chunks[#chunks+1] = p.name .. "_ids=" .. idList(p.ids) end
  end
  emu.log("CAD_SUMMARY reason=" .. reason .. " frames=" .. frames ..
    " resets=" .. resets .. " loads=" .. loads .. " mapping_errors=" .. mappingErrors ..
    " hits=" .. hits .. " active=" .. active .. "/3 status=" .. status .. " " ..
    table.concat(chunks," "))
end

for _, r in ipairs(ranges) do register(r) end
for _, p in ipairs(paths) do registerPath(p) end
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
  " addresses=physical_snesPrgRom counts=read/exec report_every_frames=" .. SUMMARY_FRAMES)
report("start")
