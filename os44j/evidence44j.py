"""Recheck release identity, VM receipts, navigation evidence and RGB screenshots."""
from hashlib import sha256
from PIL import Image
from sign44j import release,NAME
from application44j import HERE,program,scheduled_transport,Bytes,compact

def check():
    package=release()[1][NAME]
    digest=sha256(package).hexdigest()
    code=program()
    assert package[256:256+len(code)]==code
    a=Bytes()
    with compact():
        scheduled_transport(a)
        client=a.finish()
    assert code.count(client)==1
    assert client.count(bytes.fromhex('50 6a0158cd80 58 9d'))==4
    for name,label in [('actions','four same-origin'),('audit','signed app '+str(len(code))),('js','488 comparison'),('checked','native X1'),('visits','41 visits')]:
        log=(HERE/(name+'.log')).read_text()
        assert 'PASS '+label in log and 'Traceback' not in log,name
    frames={}
    private_receipts=set()
    runs={'verify':['live same-host upgrade','public article','CERN entire original','search address','confirm address','local reflow'],
          'interactive':['DOMContentLoaded','registered click','registered input','three history','new branch','script-backed click','form GET','root and same-origin','fresh navigation','back to typed'],
          'direct':['mismatched DNS','compact','atlas','full document','last two nodes','remote JPEG','remote WEBP','off-origin','CSS response'],
          'large':['streamed delivery, exact 1 MiB source'],
          'guard':['failed handler rolled back','POST refused','two-field GET'],
          'disk':['3938 rows'],'book':['cold boot'],'images':['PNG and BMP'],'bad':['malformed image']}
    private={'interactive','direct','guard','large'}
    for name,labels in runs.items():
        log=(HERE/(name+'.log')).read_text()
        lines=log.splitlines()
        assert lines[-1].startswith('PASS') and 'Traceback' not in log,name
        assert any(s.startswith('QMP tcg') and 'tpm-tis' in s for s in lines)
        hashes=[s.split()[-1] for s in lines if s.startswith('PASS installation ')]
        assert len(hashes)==1
        if name in private:
            assert hashes[0]!=digest and 'Disposable' in log
            private_receipts.add(hashes[0])
        else:
            assert hashes==[digest]
        assert 'PASS live RX and RO' in log and 'PASS closed' in log
        for label in labels:assert 'PASS '+label in log,(name,label)
        if name=='interactive':
            assert log.count('GET /find?q=river+walk HTTP/1.1')==4
            assert 'Host: other.test' not in log
        for s in lines:
            if name not in ('verify','direct','large','interactive') or not s.startswith('SCREEN '):continue
            file=HERE/(s.split()[1]+'.png')
            im=Image.open(file).convert('RGB')
            checksum=sha256(im.tobytes()).hexdigest()
            assert im.size==(1280,960) and checksum==s.split()[4],file
            frames[file.stem]=checksum
    assert len(private_receipts)==4
    steps=['planner','added','budget','typed','preview','results']
    assert len({frames[k] for k in steps})==6
    assert set(frames)==set(steps)|{'atlas','compact','end','home','cern','project','project_end','novel','confirm','search','stream'}=={p.stem for p in HERE.glob('*.png')}
    assert frames['compact']==frames['home']!=frames['end']
    print('PASS 5 release receipts, 4 separate private packages and 17 RGB frame digests',digest)

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    check()
