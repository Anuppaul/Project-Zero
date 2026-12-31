"""Persistent Q35 lab. Only QEMU writes the replacement after preparation."""
import argparse,fcntl,json,struct
from lab43g import (Path,Machine,code,lab,fixture,platform,hardware,receipts,tempfile,
                    ticket,sha,time,NAMES)
from media43e import inventory
from boot43g import maintenance

MANIFEST='lab43g.json'
FIXED=('rescue.img','spare.img','work.img','nv.img')

def prepare(root):
    root.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:
        assert (m.path/'work.img').read_bytes()==m.raw
        files=inventory(m.path,root)
        assert inventory(root)==files
        spare=(root/'spare.img').read_bytes()
        assert spare.count(m.primary)==1
        info=dict(profile='R43-G',eui=m.eui,target_sha256=sha(m.original),
                  primary_offset=spare.index(m.primary),primary_bytes=len(m.primary),
                  immutable={n:files[n] for n in FIXED})
        (root/MANIFEST).write_text(json.dumps(info,indent=2,sort_keys=True)+'\n')
        print('PASS private lab prepared with zeroed replacement',sha((root/MANIFEST).read_bytes()))

def check(root,info):
    files=inventory(root)
    if info['profile']!='R43-G' or info['immutable']!={n:files[n] for n in FIXED}:
        raise ValueError('changed recovery media')
    if (root/'release.img').stat().st_size!=67108864:
        raise ValueError('incorrect replacement size')
    serial=root/'serial.log'
    if serial.is_symlink() or (serial.exists() and (not serial.is_file() or serial.stat().st_nlink!=1)):
        raise ValueError('unsafe serial output')

class Persistent(Machine):
    def __init__(self,root,srv,info):
        self.path,self.srv,self.n=root,srv,1
        self.disk=root/'release.img'
        self.archive=root/'rescue.img'
        self.state=str(root/'tpm')
        self.raw=(root/'work.img').read_bytes()
        self.copy=self.archive.read_bytes()
        self.first=lab.bank(self.copy,0)
        length=struct.unpack_from('<I',self.first,16)[0]
        assert lab.initial(self.first[512:512+length])==self.first
        self.pin=lab.digest(self.first)
        self.anchor=lab.anchor42(self.first)
        self.pair=self.copy[51200016:51200032]
        self.catalog=lab.Oracle(self.raw).digest()
        spare=(root/'spare.img').read_bytes()
        self.spare=sha(spare)
        pos=info['primary_offset']
        assert pos>0 and info['primary_bytes']==10248
        self.primary=spare[pos:pos+info['primary_bytes']]
        # Comparison oracle only. Never mount, save or attach the expected disk.
        expected=code.media.make(self.primary,True)
        expected[51200000:51200512]=lab.native.claim(self.pair,False)
        bank=lab.bank_offset(0)
        expected[bank:bank+len(self.first)]=self.first
        assert sha(expected)==info['target_sha256']
        self.original=bytes(expected)
        _,self.ps=lab.packages()
        self.bind(info['eui'])

def recover(m):
    start=time.monotonic()
    with maintenance(),hardware(m.eui),m.attach(),lab.vm(m.path,1,m.raw,secure=True) as g:
        x=lab.Build(g,*lab.boot(g,m.path,0),m.ps,m.srv)
        counts=lab.counters(g,'release')
        events=receipts(m)
        print('BOOT 1 seconds',round(time.monotonic()-start,4),'release',counts,'events',events,flush=True)
        assert events[0]=='TRUSTED' and events[-1]=='VERIFIED' and len(set(events))==len(events)
        if events[1]=='SEALED':
            assert events[2:-1] in ([],['PUBLISH'])
        else:
            assert events[-4:]==['COMPARED','SPENT','PUBLISH','VERIFIED']
            before=events[1:-4]
            if before[0]=='BLANK':
                assert before in (['BLANK','STAGE','BOUND',*NAMES],['BLANK','BOUND',*NAMES])
            else:assert before in [['RESUME',*NAMES[i:]] for i in range(len(NAMES)+1)]
        sizes={'STAGE':512,'PUBLISH':512,**{s.upper():n*512 for s,_,n in code.PLAN}}
        assert counts[0]==sum(sizes.get(s,0) for s in events) and not counts[3]
        assert not any(lab.counters(g,d)[0] for d in ('spare','rescue'))
        assert b'PZ43:SECURE' in lab.serial(m.path)
        lab.private(x)
        print('FRAME',x.frame())
        x.stop()
        assert g.disk.read_bytes()==m.raw
    m.audit_state('spent',m.original)
    print('PASS complete replacement and spent authorization')

def run(root,action):
    if ',' in str(root) or root!=root.resolve():raise ValueError('use a direct path without commas')
    if action=='prepare':return prepare(root)
    path=root/MANIFEST
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink!=1:
        raise ValueError('missing private fixture manifest')
    with path.open() as manifest:
        fcntl.flock(manifest,fcntl.LOCK_EX|fcntl.LOCK_NB)
        info=json.load(manifest)
        check(root,info)
        with lab.Service() as srv:
            m=Persistent(root,srv,info)
            if action=='recover':recover(m)
            else:
                m.audit_state('spent',m.original)
                m.run(0,[],False,True)
        check(root,info)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','recover','boot'])
    parser.add_argument('directory',type=Path)
    args=parser.parse_args()
    with platform('tcg'),lab.profile():run(args.directory.absolute(),args.action)
