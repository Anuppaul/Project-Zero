"""Check published frame hashes and references to the installed package."""
from pathlib import Path
from hashlib import sha256
from PIL import Image
from sign44f import release,NAME
HERE=Path(__file__).resolve().parent
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    digest=sha256(release()[1][NAME]).hexdigest()
    frames=[]
    for name in ('network','book','disk','images','bad'):
        lines=(HERE/(name+'.log')).read_text().splitlines()
        assert lines[-1].startswith('PASS') and all('Traceback' not in line for line in lines)
        assert any(s.startswith('PASS installation ') and s.endswith(digest) for s in lines)
        assert any(s.startswith('QMP tcg') and 'tpm-tis' in s for s in lines)
        for s in lines:
            if not s.startswith('SCREEN '):continue
            file=HERE/(s.split()[1]+'.png')
            if name=='network' and file.exists():
                im=Image.open(file).convert('RGB')
                assert im.size==(1280,960) and sha256(im.tobytes()).hexdigest()==s.split()[4],file
                frames.append(file.name)
    assert set(frames)=={'example.png','search.png','confirm.png','nasa.png'}
    assert sorted(set(frames))==sorted(p.name for p in HERE.glob('*.png'))
    print('PASS five package receipts and',len(set(frames)),'RGB frame hashes',digest)
