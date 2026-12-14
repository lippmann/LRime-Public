-- Feed Kagiroi a private kana projection; never rewrite the shared LRime buffer.
local upstream = require("kagiroi/kagiroi_translator")
local M = {}

function M.init(env)
  env.romaji = Component.Translator(env.engine, Schema("kagiroi_romaji"), "translator", "script_translator")
  upstream.init(env)
end

function M.fini(env)
  upstream.fini(env)
end

local function iter(translator, input, seg)
  local results = translator and translator:query(input, seg)
  if not results then return function() end end
  local step, state, prev = results:iter()
  return function()
    local c = step(state, prev)
    prev = c
    return c
  end
end

local function to_kana(input, env)
  if #input > 96 or not input:match("^[a-z]+$") then return end
  local kana, pending, boundary = "", "", {}
  for i = 1, #input do
    pending = pending .. input:sub(i,i)
    if #pending > 7 then return end
    local seg = Segment(0, #pending)
    seg.tags = Set{"kagiroi"}
    local c = iter(env.romaji, pending, seg)()
    if c and c._end > 0 and c._end <= #pending and not c.text:find("[a-zA-Z]") then
      kana = kana .. c.text
      pending = pending:sub(c._end+1)
      boundary[#kana] = i - #pending
    end
  end
  if pending == "n" then
    kana = kana .. "ん"
    boundary[#kana] = #input
    pending = ""
  end
  if pending ~= "" or kana == "" then return end
  return kana, boundary
end

function M.func(input, seg, env)
  if not input:match("^[a-z]+$") then return end
  local kana, boundary = to_kana(input, env)
  local seen = {}
  local function yield_lex(lex)
    local surface = lex.surface
    local raw_end = boundary[#surface]
    if not raw_end or raw_end ~= #input or seen[lex.candidate] then return false end
    if not lex.left_id or not lex.right_id or lex.candidate == "" then return false end
    seen[lex.candidate] = true
    local entry = DictEntry()
    entry.text = lex.candidate .. "|" .. lex.left_id .. " " .. lex.right_id
    entry.custom_code = surface .. " "
    entry.preedit = input
    local phrase = Phrase(env.mem, "kagiroi_lex", seg.start, seg.start + raw_end, entry):toCandidate()
    yield(ShadowCandidate(phrase, "kagiroi", lex.candidate, surface))
    return true
  end
  if kana then
    env.viterbi:analyze(kana)
    local best = env.viterbi:best_n()
    for _ = 1, 3 do
      local lex = best()
      if not lex then break end
      yield_lex(lex)
    end
  end
  -- Preserve the user's historical Japanese wordlist and live Japanese UserDB,
  -- but do not call the old public nihongo-r dictionary.
  local history = iter(env.jp_history, input, seg)
  for _ = 1, 12 do
    local c = history()
    if not c then break end
    if c._end == seg._end and not seen[c.text] then
      seen[c.text] = true
      if c.comment == "" then c.comment = kana or "日" end
      yield(c)
    end
  end
  if kana and not seen[kana] then
    yield(Candidate("kagiroi", seg.start, seg._end, kana, "かな"))
  end
end

return M
