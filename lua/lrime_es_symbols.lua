-- Intentional punctuation/diacritic input, only while the composition is empty.
local M = {}
local lo = {a="á",e="é",i="í",o="ó",u="ú",n="ñ",v="ü",["?"]="¿",["!"]="¡"}
local hi = {A="Á",E="É",I="Í",O="Ó",U="Ú",N="Ñ",V="Ü"}
function M.init(env) env.pending = false end
function M.func(key, env)
  if key:release() then return 2 end
  local k = key.keycode
  local ctx = env.engine.context
  if k == 0x3B and key:ctrl() and not key:alt() and not key:super()
     and not key:shift() and ctx.input == "" then
    env.pending = not env.pending
    return 1
  end
  if not env.pending then return 2 end
  if k == 0xffe1 or k == 0xffe2 or k == 0xffe3 or k == 0xffe4 then return 2 end
  env.pending = false
  if k == 0xff1b then return 1 end
  if key:ctrl() or key:alt() or key:super() or k < 32 or k > 126 then return 2 end
  local ch = string.char(k)
  if key:shift() then
    if ch == "/" then ch = "?" elseif ch == "1" then ch = "!" else ch = ch:upper() end
  end
  local symbol = lo[ch] or hi[ch]
  if not symbol then return 2 end
  env.engine:commit_text(symbol)
  return 1
end
return M
