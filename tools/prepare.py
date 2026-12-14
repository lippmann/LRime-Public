"""Assemble a fresh LRime install from this repository and pinned public dependencies."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib, json, pathlib, re, shutil, subprocess, sys, tempfile, zipfile
P=pathlib.Path
ROOT=P(__file__).resolve().parents[1]
PINS={
 'rime/rime-luna-pinyin':'0eeea1a5e3cdb5b5367c0d3befa602cb73fa987f',
 'rime/rime-terra-pinyin':'723e51bc266cf9464530c1ddedb856aa18e3da34',
 'rime/rime-stroke':'1e8fff9b9494ddec23b0cbc526bcfd8171a6fd48',
 'rime/rime-cantonese':'259f0e48bba840c3a2e0d117539e96937f3d89bc',
 'rimeinn/rime-kagiroi':'2bf07dd681594dcc5f30cf218b80148f70f12e87',
 'iDvel/rime-ice':'a324536f15d62f0f46315c4ee93f58d01d294342',
 'LibreOffice/dictionaries':'79195b017e6d70151337856c59e7d13d311d6630',
 'hermitdave/FrequencyWords':'525f9b560de45753a5ea01069454e72e9aa541c6',
}
def fetch(url, path):
 path.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(['curl','--fail','--silent','--show-error','--location','--retry','2','--max-time','180','--output',str(path),url],check=True)
def raw(repo,name,path,blob=None):
 fetch(f'https://raw.githubusercontent.com/{repo}/{PINS[repo]}/{name}',path)
 if blob:
  data=path.read_bytes()
  if hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()!=blob:
   raise RuntimeError(f'Git blob verification failed: {repo}/{name}')
def archive(repo,out,work,prefix):
 jar=work/(prefix+'.zip')
 fetch(f'https://codeload.github.com/{repo}/zip/{PINS[repo]}',jar)
 notices=out/'third_party_licenses'/prefix
 with zipfile.ZipFile(jar) as z:
  for k in z.namelist():
   if '/' not in k or k.endswith('/'):continue
   rel=k.split('/',1)[1]
   q=P(rel)
   if q.is_absolute() or '..' in q.parts or '\\' in rel:raise ValueError(rel)
   license_file=bool(q.name.upper().startswith(('LICENSE','COPYING','NOTICE')))
   if license_file:
    dest=notices/q
   elif rel.startswith(('lua/','opencc/')) or (len(q.parts)==1 and rel.endswith(('.dict.yaml','.schema.yaml'))) or rel in ('kagiroi.yaml','kagiroi_custom_phrases.txt','essay-cantonese.txt','symbols_cantonese.yaml'):
    dest=out/q
   else:continue
   dest.parent.mkdir(parents=True,exist_ok=True)
   with z.open(k) as src,dest.open('wb') as f:shutil.copyfileobj(src,f)
def build(out,platform,work):
 shutil.copytree(ROOT/'rime',out,dirs_exist_ok=True)
 plain=[('rime/rime-luna-pinyin','luna_pinyin.dict.yaml'),('rime/rime-terra-pinyin','terra_pinyin.dict.yaml'),('rime/rime-stroke','stroke.dict.yaml')]
 ice=['cn_dicts/'+x+'.dict.yaml' for x in ['8105','base','ext','others']]+['en_dicts/en.dict.yaml']
 spanish=[
  ('LibreOffice/dictionaries','es/es_ES.aff','es_ES.aff','8ece2647bffe4e36f5deaf38f1a40e7452e9edf6'),
  ('LibreOffice/dictionaries','es/es_ES.dic','es_ES.dic','4a1b9b29175abc663949c16aacd5650475cc4f85'),
  ('hermitdave/FrequencyWords','content/2018/es/es_full.txt','es_full.txt','e0cdaef0ed4ea0e221020712635ec06f4a66896d'),
 ]
 with ThreadPoolExecutor(max_workers=8) as ex:
  jobs=[ex.submit(raw,repo,name,out/name) for repo,name in plain]
  jobs.extend(ex.submit(raw,'iDvel/rime-ice',name,out/name) for name in ice)
  jobs.extend(ex.submit(raw,repo,name,work/'sources'/dest,blob) for repo,name,dest,blob in spanish)
  jobs.extend([ex.submit(archive,'rimeinn/rime-kagiroi',out,work,'kagiroi'),ex.submit(archive,'rime/rime-cantonese',out,work,'cantonese')])
  jobs.extend(ex.submit(raw,repo,name,out/'third_party_licenses'/dest) for repo,name,dest in [
   ('iDvel/rime-ice','LICENSE','rime-ice-LICENSE'),
   ('hermitdave/FrequencyWords','README.md','FrequencyWords-README.md'),
   ('LibreOffice/dictionaries','es/README_hunspell_es.txt','RLA-ES-README.txt'),
  ])
  for j in jobs:j.result()
 subprocess.run([sys.executable,'-m','pip','install','--quiet','--disable-pip-version-check','--target',str(work/'build-deps'),'spylls==0.1.7'],check=True)
 subprocess.run([sys.executable,str(ROOT/'tools'/'build_spanish.py'),str(work)],check=True)
 shutil.copy2(work/'edits'/'lrime_es_lexicon.lua',out/'lua'/'lrime_es_lexicon.lua')
 if platform=='mac':
  p=out/'lua'/'lrime_stats_processor.lua'
  s=p.read_text(encoding='utf-8')
  s=s.replace('k==0xffc5 and key:ctrl() and not key:alt() and not key:super() and not key:shift()','k==0xffc5 and key:ctrl() and not key:alt() and not key:super() and key:shift()')
  p.write_text(s,encoding='utf-8')
 shutil.copy2(ROOT/'THIRD_PARTY.md',out/'third_party_licenses'/'THIRD_PARTY.md')
 print('Prepared clean Rime folder:',out)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('output',type=P,help='A new directory; do not point at an existing Rime folder')
 p.add_argument('--platform',choices=('windows','mac'),default='mac' if sys.platform=='darwin' else 'windows')
 a=p.parse_args()
 out=a.output.resolve()
 if out.exists():p.error('output already exists; use a fresh directory')
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='.lrime-build-',dir=out.parent) as temp:
  work=P(temp); staged=work/'data'
  build(staged,a.platform,work)
  staged.rename(out)
 print('Ready:',out)
if __name__=='__main__':main()
