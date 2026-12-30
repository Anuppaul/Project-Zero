"""Compare fresh extractions and relink every static example against the R catalog."""
import csv, hashlib, subprocess as sp, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'r30q'))
import test_legacy as legacy
from build import request,records,pinned,CORE,SDK
if not __debug__:
    raise SystemExit('Assertions required')
q,r=[Path(s).resolve() for s in sys.argv[1:]]
for kit,n in [(q,75),(r,79)]:
    listed={s.split('  ',1)[1] for s in (kit/'SHA256SUMS').read_text().splitlines()}
    assert len(listed)==n-1
    assert listed|{'SHA256SUMS'}=={str(p.relative_to(kit)) for p in kit.rglob('*') if p.is_file()}
    assert all(not p.is_symlink() and p.suffix!='.py' for p in kit.rglob('*'))
    sp.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=kit,check=True)
for p in q.rglob('*'):
    if not p.is_file():continue
    k=p.relative_to(q)
    if str(k) not in {'examples/ime-window','README.md','abi/inventory.txt','catalogs/expanded.pzc','SHA256SUMS'}:
        assert p.read_bytes()==(r/k).read_bytes() and (p.stat().st_mode & 511)==((r/k).stat().st_mode & 511)
print('PASS 79 members including 78 manifest entries, 14 prior applications and unchanged tools')
sdk,core=r/'bin/pz-sdk-expanded',r/'bin/pz-core'
pinned(sdk,SDK)
pinned(core,CORE)
raw=pinned(r/'catalogs/expanded.pzc','91206a80e095ed5470e00e6614a7751cf58aa7bb8b9d2d546f16aae1ae199898')
table=records(raw)
assert list(table.values())[:-1]==list(records((q/'catalogs/expanded.pzc').read_bytes()).values())
for i in (288,289):
    assert table[i][2]==(r/f'examples/{i}.bin').read_bytes()
assert (r/'examples/ime-window').read_bytes()==(root/'r30r/ime-visual').read_bytes()
for f in ['applications.tsv','components.tsv']:
    assert (r/'abi'/f).read_bytes()==(root/'r30r/audit'/f).read_bytes()
with (r/'abi/components.tsv').open() as f:
    assert [int(row['id']) for row in csv.DictReader(f,delimiter='\t')]==list(table)
with (r/'abi/applications.tsv').open() as f:
    apps=list(csv.reader(f,delimiter='\t'))[1:]
assert len(apps)==15 and {p.name for p in (r/'examples').iterdir() if p.suffix!='.bin'}=={a[0] for a in apps}
for name,n,kind,digest,ids in apps:
    elf=pinned(r/'examples'/name,digest)
    assert len(elf)==int(n)
    assert all(table[int(i)][2] in elf for i in ids.split(','))
mods=[legacy.database,legacy.workers,legacy.media,legacy.display,legacy.textinput,legacy.card,
      legacy.motion,legacy.paint,legacy.library,legacy.files,legacy.net]
recipes={m.name:m.code for m in mods}
recipes.update({'navigation-window':legacy.navigation.code,'preferences-window':legacy.preferences.code})
for name in [*recipes,'ime-scalar']:
    packet=request(raw,table,288) if name=='ime-scalar' else legacy.packet(raw,list(table.values()),recipes[name])
    p=sp.run([sdk,hashlib.sha256(raw).hexdigest()],input=packet,capture_output=True,timeout=10,check=True)
    assert not p.stderr and p.stdout==(r/'examples'/name).read_bytes()
    legacy.check_elf(p.stdout)
    result=sp.run([core,'inspect'],input=p.stdout,capture_output=True,timeout=5,check=True)
    assert not result.stderr
print('PASS 14 byte-identical static relinks and Core inspections under the 170-record catalog')
