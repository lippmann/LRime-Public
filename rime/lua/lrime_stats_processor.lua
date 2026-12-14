local stats=require("lrime_typing_stats")
local M={}
local last_key=nil
local last_commit=nil
local keys,seconds=0,0
local rolling={}
local function note(now)
  if last_key then
    local dt=now-last_key
    if dt>=0 and dt<=30 then seconds=seconds+dt
    else seconds=0; keys=0; if dt<0 then rolling={} end end
  end
  keys=keys+1;last_key=now
end
local function commit(ctx)
  if ctx.input==stats.marker or ctx:get_option("ascii_mode") then return end
  local t=stats.measure(ctx:get_commit_text())
  local n=stats.count(t)
  if n==0 then
    if (last_commit or 0)<os.time()-30 then keys=0;seconds=0;last_key=nil end
    return
  end
  local now=os.time()
  if last_commit and now<last_commit then rolling={} end
  last_commit=now
  t.commits=1;t.keys=keys;t.seconds=seconds
  keys,seconds=0,0
  local keep={}
  local chars=n
  for _, s in ipairs(rolling) do
    if s[1]>now-60 then keep[#keep+1]=s; chars=chars+s[2] end
  end
  if #keep>0 and keep[#keep][1]==now then keep[#keep][2]=keep[#keep][2]+n
  else keep[#keep+1]={now,n} end
  rolling=keep;t.peak=chars
  stats.store(now,t)
end
function M.init(env)
  env.commit_hook=env.engine.context.commit_notifier:connect(commit)
end
function M.fini(env)
  if env.commit_hook then env.commit_hook:disconnect() end
end
function M.func(key,env)
  if key:release() then return 2 end
  local ctx=env.engine.context
  local k=key.keycode
  local hot=(k==0xffc5 and key:ctrl() and not key:alt() and not key:super() and not key:shift())
  if ctx.input==stats.marker then
    if k==0xffe1 or k==0xffe2 or k==0xffe3 or k==0xffe4 then return 2 end
    ctx:clear()
    if hot or k==0xff1b or k==0xff0d or k==32 or (k>=48 and k<=57) then return 1 end
    return 2
  end
  if hot and ctx.input=="" and not ctx:get_option("ascii_mode") then
    ctx:push_input(stats.marker)
    return 1
  end
  if ctx:get_option("ascii_mode") or key:ctrl() or key:alt() or key:super() then return 2 end
  if k==0xff1b then keys=0;seconds=0;last_key=nil;return 2 end
  if (k>=65 and k<=90) or (k>=97 and k<=122) or
     (ctx.input~="" and ((k>=32 and k<=126) or k==0xff08 or k==0xff0d)) then note(os.time()) end
  return 2
end
return M
