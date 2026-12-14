"""Smoke-test a freshly prepared public bundle in its own Rime directory."""
import ctypes as C
import os, sys, shutil, tempfile, pathlib, re
from contextlib import contextmanager
P=pathlib.Path
class Traits(C.Structure):
    _fields_=[('data_size',C.c_int),('shared_data_dir',C.c_char_p),('user_data_dir',C.c_char_p),('distribution_name',C.c_char_p),('distribution_code_name',C.c_char_p),('distribution_version',C.c_char_p),('app_name',C.c_char_p),('modules',C.c_void_p),('min_log_level',C.c_int),('log_dir',C.c_char_p),('prebuilt_data_dir',C.c_char_p),('staging_dir',C.c_char_p)]
class Composition(C.Structure):
    _fields_=[('length',C.c_int),('cursor_pos',C.c_int),('sel_start',C.c_int),('sel_end',C.c_int),('preedit',C.c_char_p)]
class Candidate(C.Structure):
    _fields_=[('text',C.c_char_p),('comment',C.c_char_p),('reserved',C.c_void_p)]
class Menu(C.Structure):
    _fields_=[('page_size',C.c_int),('page_no',C.c_int),('last',C.c_int),('selected',C.c_int),('n',C.c_int),('candidates',C.POINTER(Candidate)),('select_keys',C.c_char_p)]
class Context(C.Structure):
    _fields_=[('data_size',C.c_int),('composition',Composition),('menu',Menu),('preview',C.c_char_p),('labels',C.c_void_p)]
class Commit(C.Structure):
    _fields_=[('data_size',C.c_int),('text',C.c_char_p)]
class Iter(C.Structure):
    _fields_=[('ptr',C.c_void_p),('index',C.c_int),('candidate',Candidate)]
def smoke(u,base,logs):
    keep=os.add_dll_directory(str(base))
    dll=C.CDLL(str(base/'rime.dll'))
    dirs=[str(p).encode('utf-8') for p in [base/'data',u,logs,u/'build']]
    mods=(C.c_char_p*4)(b'default',b'lua',b'levers',None)
    tr=Traits(C.sizeof(Traits)-4,dirs[0],dirs[1],b'Weasel',b'Weasel',b'0.17.4',b'rime.lrime-public-test',C.cast(mods,C.c_void_p),1,dirs[2],None,dirs[3])
    sid_type=C.c_size_t
    for k,a in {
        'RimeStartMaintenance':[C.c_int],'RimeSelectSchema':[sid_type,C.c_char_p],
        'RimeClearComposition':[sid_type],'RimeProcessKey':[sid_type,C.c_int,C.c_int],
        'RimeSetOption':[sid_type,C.c_char_p,C.c_int],'RimeGetContext':[sid_type,C.POINTER(Context)],
        'RimeFreeContext':[C.POINTER(Context)],'RimeGetCommit':[sid_type,C.POINTER(Commit)],
        'RimeFreeCommit':[C.POINTER(Commit)],'RimeCandidateListBegin':[sid_type,C.POINTER(Iter)],
        'RimeCandidateListNext':[C.POINTER(Iter)],'RimeCandidateListEnd':[C.POINTER(Iter)],
    }.items():getattr(dll,k).argtypes=a
    dll.RimeCreateSession.restype=sid_type
    dll.RimeSetup(C.byref(tr));dll.RimeInitialize(C.byref(tr))
    try:
        assert dll.RimeStartMaintenance(1),'deployment did not start'
        dll.RimeJoinMaintenanceThread()
        assert (u/'build'/'lrime_public.schema.yaml').is_file(),'public build unavailable'
        sid=dll.RimeCreateSession()
        assert sid and dll.RimeSelectSchema(sid,b'lrime_public'),'public schema unavailable'
        dll.RimeSetOption(sid,b'ascii_mode',0)
        dll.RimeSetOption(sid,b'simplification',1)
        def key(k,m=0): return dll.RimeProcessKey(sid,ord(k) if isinstance(k,str) else k,m)
        def start(s):
            dll.RimeClearComposition(sid)
            for k in s: assert key(k),k
        def snapshot():
            c=Context(C.sizeof(Context)-4)
            assert dll.RimeGetContext(sid,C.byref(c))
            result=(c.menu.page_no,c.menu.page_size, (c.composition.preedit or b'').decode())
            dll.RimeFreeContext(C.byref(c))
            return result
        def candidates():
            it=Iter()
            out=[]
            if dll.RimeCandidateListBegin(sid,C.byref(it)):
                try:
                    while len(out)<30 and dll.RimeCandidateListNext(C.byref(it)):
                        out.append((it.candidate.text.decode(),(it.candidate.comment or b'').decode()))
                finally:dll.RimeCandidateListEnd(C.byref(it))
            return out
        def take():
            c=Commit(C.sizeof(Commit)-4)
            if not dll.RimeGetCommit(sid,C.byref(c)):return None
            out=c.text.decode()
            dll.RimeFreeCommit(C.byref(c))
            return out
        for spell,expected in [
            ('vsgo','\u4e2d\u56fd'),('vsgorf677','\u4e2d\u56fd\u4eba'),
            ('nei0','\u4f60'),('zi-','\u5b57'),('toukyoudaigaku','\u6771\u4eac\u5927\u5b66'),
            ('hello','hello'),('manana','ma\u00f1ana'),('xmyjbk','\u663e\u773c\u5305')]:
            start(spell)
            results=[x[0] for x in candidates()]
            assert expected in results, (spell,'expected candidate missing',results[:8])
        start('ji');assert snapshot()[:2]==(0,5)
        assert key('.') and snapshot()[0]==1
        assert key(',') and snapshot()[0]==0
        for k,expected in [(',', '\uff0c'),('.', '\u3002')]:
            start('');assert key(k) and take()==expected
        start('vsgorf677');assert key('1') and take()
        start('');assert key(0xffc5,4)
        assert any('\u4eca\u65e5' in c for _,c in candidates()),'stats view unavailable'
        stats=u/'lrime_typing_stats.csv'
        assert stats.is_file() and all(re.fullmatch(r'\d{4}-\d\d-\d\d(?:,\d+){8}',line) for line in stats.read_text().splitlines())
        print('PASS: clean build, all phonetic routes, Spanish, Ice, tones, paging, punctuation and local counters')
    finally:dll.RimeFinalize()
if __name__=='__main__':
    bundle=P(sys.argv[1]).resolve()
    base=P(sys.argv[2]) if len(sys.argv)>2 else P(r'C:\Program Files (x86)\Rime\weasel-0.17.4')
    with tempfile.TemporaryDirectory(prefix='lrime-public-test-',ignore_cleanup_errors=True) as t:
        p=P(t); shutil.copytree(bundle,p/'rime')
        logs=p/'logs';logs.mkdir()
        try:smoke(p/'rime',base,logs)
        except Exception:
            for f in logs.glob('*ERROR*'):print(f.read_text(errors='replace')[-5000:],file=sys.stderr)
            raise
