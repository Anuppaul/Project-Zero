"""External physical rehearsal only; never acceptance or DBES runtime."""
import argparse, contextlib, fcntl, hashlib, json, os, pathlib, re, socket, struct, subprocess, sys, tempfile
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'r28bj'))
import owner_session as B
PUB=ROOT/'r28ai/fixtures/bundle-publisher.elf'
PUB_SHA='232c27590026de2afb4fc247bfb55e733af184b6074edb21f03a04a92083b9f6'
EXPECTED=[(1,0,0),(1,10001,1),(0,0,0)]
GUIDE="""Inventory tally — manual rehearsal (180 seconds after launch)
1. Click Received + once; values must read 1, 0, 0.
2. Click Export once (row 1).
3. Click Packed + once; values 1, 1, 0.
4. With Packed + still focused, press Shift+Enter once; values 1, 10001, 0.
5. Click Rejected + once; values 1, 10001, 1.
6. Click Export once (row 2).
7. Click Reset once; values 0, 0, 0.
8. Click Export once (row 3).
9. Click Close once. Do not export any extra rows.
"""
def need(ok,msg):
    if not ok:raise ValueError(msg)
@contextlib.contextmanager
def publisher():
    parent=os.open(PUB.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:data,_=B.read(parent,PUB.name,30000,False)
    finally:os.close(parent)
    need(hashlib.sha256(data).hexdigest()==PUB_SHA,'publisher identity')
    fd=os.memfd_create('pz-rehearsal',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
    try:
        pos=0
        while pos<len(data):
            n=os.write(fd,data[pos:]);need(n>0,'stage write');pos+=n
        fcntl.fcntl(fd,1033,15)
        need(fcntl.fcntl(fd,1034)==15 and os.pread(fd,len(data)+1,0)==data,'sealed image')
        ro=os.open(f'/proc/self/fd/{fd}',os.O_RDONLY|os.O_CLOEXEC)
        try:
            need(B.ident(os.fstat(ro))==B.ident(os.fstat(fd)) and fcntl.fcntl(ro,1034)==15,'sealed reopen')
            yield ro
        finally:os.close(ro)
    finally:os.close(fd)
def diagnose(raw,ins):
    need(289<=len(raw)<=66320,'bundle length')
    magic,v,m,r,c,p,res=struct.unpack_from('<8s6I',raw)
    need((magic,v,m,p,res)==(b'PZWSES01',1,0,128,0) and 129<=r<=640 and c<=65520 and c%21==0 and len(raw)==32+r+c+p,'summary bundle framing')
    code,proof=B.native(ins,[],{},raw)
    need(code==0 and proof==raw[-128:],'native inspector refused bundle')
    data=raw[32+r:32+r+c]
    need(re.fullmatch(rb'(?:[0-9]{6},[0-9]{6},[0-9]{6}\n)*',data) is not None,'CSV format')
    rows=[tuple(map(int,s.split(b','))) for s in data.splitlines()]
    differences=[]
    for n in range(max(len(rows),len(EXPECTED))):
        actual=rows[n] if n<len(rows) else None
        expected=EXPECTED[n] if n<len(EXPECTED) else None
        if actual!=expected:differences.append(dict(row=n+1,actual=actual,expected=expected))
    return dict(status='REHEARSAL_EXACT' if not differences else 'REHEARSAL_MISMATCH',integrity='VERIFIED',actual_rows=rows,expected_rows=EXPECTED,differences=differences,bundle_sha256=B.digest(raw))
def session(pub,ins,sock,fd,cookie):
    code,out=B.native(pub,['summary','180','summary.bundle'],{3:sock.fileno(),4:fd},cookie,190,spawned=sock.close)
    need(code==0 and not out,'native publisher did not complete; any remaining bundle is unqualified')
    raw,_=B.read(fd,'summary.bundle',66320)
    return diagnose(raw,ins)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--interactive',action='store_true',help='explicitly open manual rehearsal')
    a=p.parse_args()
    print(GUIDE,flush=True)
    if not a.interactive:return 0
    os.umask(0o077)
    result=dict(schema='PZDBES-REHEARSAL-1',status='BLOCKED',production='NOT_ACCEPTED',physical_witness=False,acceptance=False,stage='preflight')
    path=pathlib.Path(tempfile.mkdtemp(prefix='owner-rehearsal-',dir=ROOT))
    print('Private packet:',path,flush=True)
    fd=B.privdir(path)
    try:
        result['preflight']=B.preflight()
        if result['preflight']!=B.TARGET:result['reason']='Target Ubuntu 26.04 local X11 display required'
        else:
            result['stage']='sealed-native-images'
            with publisher() as pub,B.pinned(('bundle',)) as images:
                result['stage']='local-authorization'
                display,cookie=B.local_authority()
                result['stage']='local-connect'
                with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
                    sock.settimeout(5);sock.connect(display);sock.settimeout(None)
                    result['stage']='native-publication-and-inspection'
                    result['status']='REHEARSAL_FAILED'
                    result.update(session(pub,images['bundle'],sock,fd,cookie))
                    result['stage']='completed'
    except (OSError,ValueError,subprocess.SubprocessError):
        result['reason']='Authorized local rehearsal unavailable or native publication/inspection failed'
    finally:
        try:B.put(fd,'rehearsal.json',(json.dumps(result,indent=2)+'\n').encode())
        finally:os.close(fd)
    print(json.dumps(result,indent=2));print('Private packet:',path)
    return {'REHEARSAL_EXACT':0,'REHEARSAL_MISMATCH':1,'REHEARSAL_FAILED':1,'BLOCKED':3}[result['status']]
if __name__=='__main__':sys.exit(main())
