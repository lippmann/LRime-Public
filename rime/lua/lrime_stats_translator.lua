local stats=require("lrime_typing_stats")
return function(input,seg)
  if input~=stats.marker then return end
  yield(Candidate("lrime_stats",seg.start,seg._end,"",stats.report()))
end
