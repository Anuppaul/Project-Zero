"""Verify package receipts and full-frame RGB checksums outside the guest."""
from hashlib import sha256
from PIL import Image
from sign44h import release,NAME
from application44h import HERE,program

def check():
    pkg=release()[1][NAME]
    digest=sha256(pkg).hexdigest()
    assert pkg[256:256+len(program())]==program()
    frames={}
    for name in ['network','book','disk','images','bad','direct','large']:
        log=(HERE/(name+'.log')).read_text()
        lines=log.splitlines()
        assert lines[-1].startswith('PASS') and 'Traceback' not in log
        assert any(s.startswith('QMP tcg') and 'tpm-tis' in s for s in lines)
        hashes=[s.split()[-1] for s in lines if s.startswith('PASS installation ')]
        assert len(hashes)==1
        if name in ('direct','large'):
            assert hashes[0]!=digest and 'Disposable' in log
        else:assert hashes==[digest]
        assert 'PASS live RX and RO' in log and 'PASS closed' in log
        if name=='network':
            for label in ['cern address','CERN entire original','search address','confirm address','local reflow']:
                assert 'PASS '+label in log
        if name=='direct':
            for label in ['mismatched DNS','compact','atlas','full document','last two nodes','remote JPEG','remote WEBP','off-origin','CSS response']:
                assert 'PASS '+label in log
        if name=='large':assert 'PASS streamed delivery, exact 1 MiB source' in log
        for s in lines:
            if name in ('network','direct','large') and s.startswith('SCREEN '):
                file=HERE/(s.split()[1]+'.png')
                im=Image.open(file).convert('RGB')
                checksum=sha256(im.tobytes()).hexdigest()
                assert im.size==(1280,960) and checksum==s.split()[4],file
                frames[file.stem]=checksum
    assert set(frames)=={'atlas','compact','end','home','cern','confirm','search','stream'}=={p.stem for p in HERE.glob('*.png')}
    assert frames['compact']==frames['home']!=frames['end']
    print('PASS 5 release receipts, 2 private test packages, 8 RGB frame digests',digest)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    check()
