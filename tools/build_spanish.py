
import sys, pathlib, re, unicodedata, json, collections, heapq
P=pathlib.Path; root=P(sys.argv[1]); source=root/'sources'; out=root/'edits';out.mkdir(exist_ok=True)
sys.path.insert(0,str(root/'build-deps'))
from spylls.hunspell import Dictionary
spanish=Dictionary.from_files(str(source/'es_ES'))
pattern=re.compile(r'^[a-záéíóúüñ]{2,36}$')
manual='sí tú él mí té sé dé más aún cómo cuándo dónde adónde cuál cuáles quién quiénes qué cuánto cuántos cuánta cuántas cuán sólo mañana año años niño niña canción canciones corazón información conversación país países español española pingüino vergüenza lingüística lingüístico habría hablé hablábamos había habían está están estás estaría podría podrías inglés francés alemán japonés japonés también quizás jamás sofá café menú número teléfono música película difícil fácil árbol árboles útil útiles ponía españolísimo'.split()
def code(w):
 return ''.join(c for c in unicodedata.normalize('NFD',w) if not unicodedata.combining(c))
groups=collections.defaultdict(dict); freq={}; total=0; examined=0; attest=0
with (source/'es_full.txt').open(encoding='utf-8-sig') as f:
 for line in f:
  parts=line.split()
  if len(parts)!=2 or not parts[1].isdigit(): continue
  total+=1
  w=unicodedata.normalize('NFC',parts[0].lower()); count=int(parts[1])
  if not pattern.fullmatch(w): continue
  key=code(w)
  if key==w:
   if count>=5: freq[w]=max(freq.get(w,0),count)
   continue
  if count<3: continue
  examined+=1
  if spanish.lookup(w):
   groups[key][w]=max(groups[key].get(w,0),count)
   attest+=1
for w in manual:
 if spanish.lookup(w): groups[code(w)].setdefault(w,3)
boost={"manana":"mañana","cancion":"canción","canciones":"canciones","si":"sí","hablabamos":"hablábamos","pinguino":"pingüino","espana":"españa","japones":"japonés","corazon":"corazón","pais":"país"}
pairs=0; total_forms=0
dest=out/'lrime_es_lexicon.lua'
with dest.open('w',encoding='utf-8',newline='\n') as f:
 f.write('-- Generated: FrequencyWords/OpenSubtitles counts and LibreOffice RLA-ES es_ES spelling validation.\n')
 f.write('-- See LRime-ES-SOURCES.md for pinned revisions and attribution. No private user data.\nreturn {\n')
 for key, choices in sorted(groups.items()):
  listed=sorted(choices,key=lambda w:(w!=boost.get(key),-choices[w],w))[:2]
  total_forms+=len(listed)
  # Ambiguous spellings are never silently rewritten; retain a valid unaccented form.
  if key in freq and spanish.lookup(key):
   listed.append(key)
   pairs+=1
  f.write('  ["'+key+'"]={'+','.join('"'+w+'"' for w in listed)+'},\n')
 f.write('}\n')
assert len(groups)>3500, f'insufficient coverage: {len(groups)}'
assert all(boost[k] in groups[k] for k in ('manana','cancion','hablabamos','pinguino','pais'))
print(json.dumps(dict(corpus_records=total,accented_forms_checked=examined,accented_forms_accepted=attest,index_keys=len(groups),retained_accented_forms=total_forms,ambiguous_spellings=pairs)),flush=True)
