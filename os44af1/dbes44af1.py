"""DBES Core placement of the signed engine tail. The temporary ELF is never run."""
import hashlib,os,struct,subprocess,tarfile,tempfile
from functools import lru_cache
from pathlib import Path
from edges44af1 import compact,ORIGIN
from layout44af1 import Bytes,HERE
from znbee44af1 import MAGIC
from js44af1 import engine

PIN='665f9e559db192c1518dd8aa666fa0ef0fae43b5f2cdb1c613bf9fe957462e1e'
KIT='project-zero-expanded-r30r-lab-linux-x86_64'

def request(tail):
    a=Bytes()
    with compact():
        engine(a)
        a.l('failed')
        expected=a.finish()
    if expected!=tail[:-5] or tail[-5]!=233:raise ValueError('engine mismatch')
    lo=expected.index(MAGIC)
    hi=a.labels['zn_end']-ORIGIN
    points=[0,lo,hi,len(tail)]
    payload=bytearray(tail)
    def part(x):
        if not 0<=x<len(tail):raise ValueError('link offset')
        return int(x>=lo)+int(x>=hi)
    refs=[]
    for src,dst in a.rel32:
        i,k=part(src),part(dst)
        if 1 not in (i,k):continue
        if src+4>points[i+1]:raise ValueError('split relocation')
        refs.append(struct.pack('<6I',i,src-points[i],k,dst-points[k],1,0))
        payload[src:src+4]=bytes(4)
    if not 5<len(refs)<=256:raise ValueError('record count')
    desc=b''.join(struct.pack('<4I',b-a,b-a,1,0) for a,b in zip(points,points[1:]))
    return struct.pack('<8s6I',b'PZLAY02',3,len(refs),0,0,len(tail),0)+desc+b''.join(refs)+payload

def core(req,negative=False):
    with tarfile.open(HERE.parent/'r30r'/'dist'/(KIT+'.tar.gz'),'r:gz') as arc:
        raw=arc.extractfile(KIT+'/bin/pz-core').read()
    if hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError('DBES identity')
    with tempfile.TemporaryDirectory() as work:
        exe=Path(work).resolve()/'pz-core'
        exe.write_bytes(raw)
        exe.chmod(0o500)
        def run(cmd,data):
            return subprocess.run([str(exe),cmd],input=data,stdout=subprocess.PIPE,
                                  cwd=work,env={},timeout=10)
        result=run('link',req)
        if negative:
            if result.returncode!=2 or result.stdout:raise ValueError('unexpected link outcome')
            return
        result.check_returncode()
        run('inspect',result.stdout).check_returncode()
        return result.stdout[288:]

@lru_cache(maxsize=2)
def link(tail):
    linked=core(request(tail))
    if linked!=tail:raise ValueError('DBES reference disagreement')
    return linked

if __name__=='__main__':
    from sign44af1 import release,NAME
    from extent44af1 import unpack,SPLIT
    signed=unpack(release()[1][NAME])[SPLIT:]
    req=request(signed)
    if core(req)!=signed:raise ValueError('signed image')
    print('PASS DBES Core',PIN,'three RX components, REL32 records',struct.unpack_from('<I',req,12)[0])
    print('PASS native link and inspection twice, signed tail',len(signed),hashlib.sha256(signed).hexdigest())
    core(req[:-1],True)
    core(req[:80]+bytes([3])+req[81:],True)
    print('PASS refused truncation and invalid component index')
