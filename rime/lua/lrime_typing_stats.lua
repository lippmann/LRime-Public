-- Local aggregate counts. Never write text, codes, app names, or per-key timestamps.
local M = {}
M.marker = "~lrimestats~"
local function stats_path()
  return rime_api.get_user_data_dir() .. "/lrime_typing_stats.csv"
end
local function totals()
  return { han=0,kana=0,latin=0,digit=0,commits=0,keys=0,seconds=0,peak=0 }
end
function M.measure(text)
  local t = totals()
  if not text or text == "" then return t end
  pcall(function()
    for _, cp in utf8.codes(text) do
      if (cp>=0x3400 and cp<=0x9fff) or (cp>=0xf900 and cp<=0xfaff)
         or (cp>=0x20000 and cp<=0x323af) then t.han=t.han+1
      elseif (cp>=0x3041 and cp<=0x309f) or (cp>=0x30a1 and cp<=0x30ff)
         or (cp>=0x31f0 and cp<=0x31ff) or (cp>=0xff66 and cp<=0xff9f) then t.kana=t.kana+1
      elseif (cp>=65 and cp<=90) or (cp>=97 and cp<=122)
         or (cp>=0xc0 and cp<=0x24f and cp~=0xd7 and cp~=0xf7)
         or (cp>=0xff21 and cp<=0xff3a) or (cp>=0xff41 and cp<=0xff5a) then t.latin=t.latin+1
      elseif (cp>=48 and cp<=57) or (cp>=0xff10 and cp<=0xff19) then t.digit=t.digit+1 end
    end
  end)
  return t
end
function M.count(t) return t.han+t.kana+t.latin+t.digit end
function M.store(now,t)
  local f=io.open(stats_path(),"a")
  if not f then return end
  f:write(string.format("%s,%d,%d,%d,%d,%d,%d,%d,%d\n",os.date("%Y-%m-%d",now),
    t.han,t.kana,t.latin,t.digit,t.commits,t.keys,t.seconds,t.peak))
  f:close()
end
local cols={"han","kana","latin","digit","commits","keys","seconds"}
local function add(t,v,p)
  for i,col in ipairs(cols) do t[col]=t[col]+tonumber(v[i]) end
  t.peak=math.max(t.peak,tonumber(p))
end
function M.report()
  local d,w,a=totals(),totals(),totals()
  local now=os.time()
  local day=os.date("%Y-%m-%d",now)
  local cal=os.date("*t",now)
  cal.day=cal.day-((cal.wday+5)%7)
  cal.hour,cal.min,cal.sec=12,0,0
  local week=os.date("%Y-%m-%d",os.time(cal))
  for _, path in ipairs({stats_path(), (stats_path():gsub("%.csv$", "_peer.csv"))}) do
  local f=io.open(path,"r")
  if f then
    for row in f:lines() do
      local a0,a1,a2,a3,a4,a5,a6,a7,a8=row:match("^(%d%d%d%d%-%d%d%-%d%d),(%d+),(%d+),(%d+),(%d+),(%d+),(%d+),(%d+),(%d+)$")
      if a0 then
        local v={a1,a2,a3,a4,a5,a6,a7}
        add(a,v,a8)
        if a0>=week and a0<=day then add(w,v,a8) end
        if a0==day then add(d,v,a8) end
      end
    end
    f:close()
  end
  end
  local function speed(t)
    if t.seconds<10 then return "样本不足" end
    return string.format("%.0f 字/分",M.count(t)*60/t.seconds)
  end
  return table.concat({
    string.format("今日 %d 字 · 均速 %s · 60秒峰值 %d",M.count(d),speed(d),d.peak),
    string.format("汉字 %d / 假名 %d / 拉丁 %d / 数字 %d",d.han,d.kana,d.latin,d.digit),
    string.format("本周 %d 字 · 均速 %s · 累计 %d 字",M.count(w),speed(w),M.count(a)),
    string.format("今日 %d 次上屏 · %d 键 · %s 键/字",d.commits,d.keys,
      M.count(d)>0 and string.format("%.2f",d.keys/M.count(d)) or "—"),
  },"\n")
end
return M
