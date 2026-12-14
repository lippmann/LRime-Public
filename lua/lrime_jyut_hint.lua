-- Read-only Jyutping annotations for Chinese candidates. Index is built from the
-- installed rime-cantonese characters, words and phrases, not the live UserDB.
local M = {}
local N, CACHE_LIMIT, MAX_CHARS = 256, 24, 12
local function is_han(cp)
  return (cp >= 0x3400 and cp <= 0x4dbf) or (cp >= 0x4e00 and cp <= 0x9fff)
    or (cp >= 0xf900 and cp <= 0xfaff) or (cp >= 0x20000 and cp <= 0x323af)
end
function M.init(env)
  local s = {path = rime_api.get_user_data_dir() .. "/lua/lrime_jyut_readings.tsv", slots={}, cache={}, order={}}
  env.lrime_jyut_hint = s
  local f=io.open(s.path,"rb")
  if f then
    for i=0,N-1 do
      local a,b=(f:read("*l") or ""):match("^(%d+) (%d+)$")
      if not a then s.slots={};break end
      s.slots[i]={tonumber(a),tonumber(b)}
    end
    f:close()
  end
  if Opencc then
    local ok, cc=pcall(Opencc,"s2t.json")
    if ok then s.s2t=cc end
  end
end
local function lookup(s, word)
  local cp = utf8.codepoint(word)
  if not cp then return end
  local bucket = cp % N
  if s.cache[bucket] == nil then
    local slot=s.slots[bucket]
    if not slot or slot[2]==0 then return end
    local f=io.open(s.path,"rb")
    if not f then return end
    f:seek("set",slot[1])
    local blob=f:read(slot[2]) or ""
    f:close()
    local data={}
    for w, reading in blob:gmatch("([^\t\n]+)\t([^\n]+)\n") do data[w]=reading end
    s.cache[bucket]=data
    s.order[#s.order+1]=bucket
    if #s.order > CACHE_LIMIT then s.cache[table.remove(s.order,1)]=nil end
  end
  return s.cache[bucket][word]
end
local function distinct_lookup(s, word)
  local direct=lookup(s,word)
  if direct then return direct end
  if s.s2t then
    local ok, converted=pcall(function() return s.s2t:convert(word) end)
    if ok and converted and converted~=word then return lookup(s,converted) end
  end
end

-- Collapse tone variants but keep different spellings as separate entries.
local function compact(readings)
  local order, groups = {}, {}
  for reading in readings:gmatch("[^/]+") do
    reading=reading:match("^%s*(.-)%s*$")
    local plain=reading:gsub("[1-6]","")
    local group=groups[plain]
    if not group then
      group={reading}
      groups[plain]=group
      order[#order+1]=group
    else
      local tones=reading:gsub("[a-z]","")
      if tones:find(" ",1,true) then tones="("..tones..")" end
      group[#group+1]=tones
    end
  end
  local formatted={}
  for i, group in ipairs(order) do formatted[i]=table.concat(group,"/") end
  return table.concat(formatted," / ")
end



function M.comment(env, word)
  local s=env.lrime_jyut_hint
  local n=utf8.len(word)
  if not s or not n or n == 0 or n > MAX_CHARS then return "" end
  for _, cp in utf8.codes(word) do if not is_han(cp) then return "" end end
  local full=distinct_lookup(s, word)
  if full then return compact(full) end
  if n == 1 then return "" end
  local readings = {}
  for _, cp in utf8.codes(word) do
    local item=distinct_lookup(s,utf8.char(cp))
    if not item then return "" end
    item=compact(item)
    readings[#readings+1]=item:find(" / ",1,true) and ("("..item:gsub(" / ","/")..")") or item
  end
  return table.concat(readings," ")
end
return M
