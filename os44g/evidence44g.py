"""Validate package receipts and full-frame RGB digests independently of the VM runs."""
from hashlib import sha256
from PIL import Image
from sign44g import release,NAME
from application44g import transport,Bytes,HERE

def check():
    pkg=release()[1][NAME]
    digest=sha256(pkg).hexdigest()
    frames=set()
    for name in ['network','book','disk','images','bad','issuer','direct','large']:
        log=(HERE/(name+'.log')).read_text()
        lines=log.splitlines()
        assert lines[-1].startswith('PASS') and 'Traceback' not in log
        assert any(s.startswith('QMP tcg') and 'tpm-tis' in s for s in lines)
        hashes=[s.split()[-1] for s in lines if s.startswith('PASS installation ')]
        assert len(hashes)==1
        if name in ('issuer','direct','large'):
            assert hashes[0]!=digest and 'Disposable' in log
        else:assert hashes==[digest]
        if name=='issuer':
            a=Bytes();transport(a);raw=a.finish()
            assert raw in pkg and sha256(raw).hexdigest() in log and 'PASS ISRG Root X1' in log
        if name=='network':
            assert 'PASS wiki address' in log and 'PASS local reflow' in log
        if name=='direct':assert 'PASS mismatched DNS' in log and 'PASS compact' in log
        if name=='large':assert 'PASS streamed delivery' in log
        for s in lines:
            if name in ('network','direct','large') and s.startswith('SCREEN '):
                file=HERE/(s.split()[1]+'.png')
                im=Image.open(file).convert('RGB')
                assert im.size==(1280,960) and sha256(im.tobytes()).hexdigest()==s.split()[4],file
                frames.add(file.stem)
    assert frames=={'atlas','compact','wiki','confirm','search','example','stream'}=={p.stem for p in HERE.glob('*.png')}
    print('PASS 5 release receipts, 3 separate test packages, 7 RGB frame digests',digest)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    check()
