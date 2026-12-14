-- Windows: 6, 7, 8, 9, 0, minus select tones 1-6 while spelling.
local quick_tone = { [54]="!", [55]="@", [56]="#", [57]="$", [48]="%", [45]="^" }
local tone_chars = { ["!"]=true,["@"]=true,["#"]=true,["$"]=true,["%"]=true,["^"]=true,
                     ["="]=true,["6"]=true,["3"]=true,["4"]=true,["7"]=true }
local bare_tone_digit = { [51]=true,[52]=true }
-- Buffer a Mandarin double-pinyin run and put suffix-entered tones in syllable order.
local ordered_tones = { ["!"]=true, ["@"]=true, ["#"]=true, ["$"]=true }
local function write_input(c, value)
  c.input = value
  c.caret_pos = #value
end
local function render(run, tones)
  local result = {}
  for i = 1, #run, 2 do
    result[#result+1] = run:sub(i,i+1)
    result[#result+1] = tones[(i+1)/2] or ""
  end
  return table.concat(result)
end


return function(key, env)
  if key:release() or key:alt() or key:super() then return 2 end
  local c = env.engine.context
  if c:get_option("ascii_mode") then return 2 end
  local code = key.keycode
  if key:ctrl() then return 2 end
  local raw = c.input
  local composing = c:is_composing()
  local tone = composing and raw:match("^[a-z]") and not key:shift() and quick_tone[code] or nil
  -- Preserve the optional Mandarin light tone shortcut, outside the six-key sequence.
  if composing and (code == 38 or (code == 55 and key:shift())) then tone = "7" end
local order = env.ordered
  if order and (raw ~= order.expected or c.caret_pos ~= #raw) then
    env.ordered = nil
    order = nil
  end
  if order and code == 0xff08 and not key:shift() then
    table.remove(order.tones)
    if #order.tones == 0 then env.ordered = nil end
    order.expected = render(order.run, order.tones)
    write_input(c, order.expected)
    return 1
  end
  if tone and ordered_tones[tone] and composing and c.caret_pos == #raw and c:has_menu() then
    local fresh = not order and #raw >= 4 and #raw % 2 == 0 and raw:match("^[a-z]+$")
    if fresh then order = { run = raw, tones = {} } end
    if order then
      if #order.tones >= #order.run/2 then return 1 end
      order.tones[#order.tones+1] = tone
      local proposal = render(order.run, order.tones)
      write_input(c, proposal)
      local candidate = c:get_selected_candidate()
      if candidate and candidate.start == 0 and candidate._end == #proposal
          and utf8.len(candidate.text) == #order.run/2 then
        order.expected = proposal
        env.ordered = order
        return 1
      end
      table.remove(order.tones)
      write_input(c, raw)
      if not fresh then return 1 end
    end
  end
  if tone and not ordered_tones[tone] then env.ordered = nil end

  if not tone then
    if bare_tone_digit[code] and composing and not c:has_menu() then return 1 end
    if code == 61 and (not composing or raw:sub(-1) == "=") then return 1 end
    return 2
  end
  if not composing then return 2 end
  if c.caret_pos ~= #raw then return 1 end
  local tail = raw:sub(-1)
  local previous = tone_chars[tail] and tail or nil
  if previous then
    if previous == tone then return 1 end
    c:pop_input(1)
  elseif not tail:match("[a-z]") then
    return 1
  end
  c:push_input(tone)
  local candidate = c:get_selected_candidate()
  if not candidate or candidate._end < #c.input then
    c:pop_input(1)
    if previous then c:push_input(previous) end
  end
  return 1
end
