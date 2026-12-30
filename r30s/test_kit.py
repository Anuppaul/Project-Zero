"""Compare fresh extractions and relink every static example against the S catalog."""
import csv, hashlib, subprocess as sp, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'r30q'))
import test_legacy as legacy
from test_text import CAT
import clients
from build import request,records,pinned,CORE,SDK
if not __debug__:
    raise SystemExit('Assertions required')
q,r=[Path(s).resolve() for s in sys.argv[1:]]
for kit,n in [(q,79),(r,85)]:
    listed={s.split('  ',1)[1] for s in (kit/'SHA256SUMS').read_text().splitlines()}
    assert len(listed)==n-1
    assert listed|{'SHA256SUMS'}=={str(p.relative_to(kit)) for p in kit.rglob('*') if p.is_file()}
    assert all(not p.is_symlink() and p.suffix!='.py' for p in kit.rglob('*'))
    sp.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=kit,check=True)
for p in q.rglob('*'):
    if not p.is_file():continue
    k=p.relative_to(q)
    if str(k) not in {'abi/applications.tsv','abi/components.tsv','README.md','abi/inventory.txt','catalogs/expanded.pzc','SHA256SUMS'}:
        assert p.read_bytes()==(r/k).read_bytes() and (p.stat().st_mode & 511)==((r/k).stat().st_mode & 511)
print('PASS 85 members including 84 manifest entries, 15 prior applications and unchanged tools')
sdk,core=r/'bin/pz-sdk-expanded',r/'bin/pz-core'
pinned(sdk,SDK)
pinned(core,CORE)
raw=pinned(r/'catalogs/expanded.pzc',CAT)
table=records(raw)
assert list(table.values())[:-3]==list(records((q/'catalogs/expanded.pzc').read_bytes()).values())
for i in (288,289,290,291,292):
    assert table[i][2]==(r/f'examples/{i}.bin').read_bytes()
assert (r/'examples/ime-window').read_bytes()==(root/'r30r/ime-visual').read_bytes()
for f in ['applications.tsv','components.tsv']:
    assert (r/'abi'/f).read_bytes()==(root/'r30s/audit'/f).read_bytes()
with (r/'abi/components.tsv').open() as f:
    assert [int(row['id']) for row in csv.DictReader(f,delimiter='\t')]==list(table)
with (r/'abi/applications.tsv').open() as f:
    apps=list(csv.reader(f,delimiter='\t'))[1:]
assert len(apps)==17 and {p.name for p in (r/'examples').iterdir() if p.suffix!='.bin'}=={a[0] for a in apps}
for name,n,kind,digest,ids in apps:
    elf=pinned(r/'examples'/name,digest)
    assert len(elf)==int(n)
    assert all(table[int(i)][2] in elf for i in ids.split(','))
mods=[legacy.database,legacy.workers,legacy.media,legacy.display,legacy.textinput,legacy.card,
      legacy.motion,legacy.paint,legacy.library,legacy.files,legacy.net]
recipes={m.name:m.code for m in mods}
recipes.update({'navigation-window':legacy.navigation.code,'preferences-window':legacy.preferences.code})
recipes.update({'text-shape':clients.shape,'text-ink':clients.ink})
raw_files=list((r/'examples').glob('*.bin'))
assert len(raw_files)==43
for f in raw_files:assert table[int(f.stem)][2]==f.read_bytes()
selected={int(i) for a in apps for i in a[4].split(',')}
assert len(selected)==58
print('PASS 43 exact standalone payloads and 58 directly selected or embedded IDs')
for name in [*recipes,'ime-scalar']:
    packet=request(raw,table,288) if name=='ime-scalar' else legacy.packet(raw,list(table.values()),recipes[name])
    p=sp.run([sdk,hashlib.sha256(raw).hexdigest()],input=packet,capture_output=True,timeout=10,check=True)
    assert not p.stderr and p.stdout==(r/'examples'/name).read_bytes()
    legacy.check_elf(p.stdout)
    result=sp.run([core,'inspect'],input=p.stdout,capture_output=True,timeout=5,check=True)
    assert not result.stderr
print('PASS 16 byte-identical static relinks and Core inspections under the 173-record catalog')
