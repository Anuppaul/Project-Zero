"""External whole active archive ELF/host dependency audit."""
import sys,subprocess,struct
from pathlib import Path
root=Path(sys.argv[1]); count=0;dynamic=[]
for p in sorted(root.rglob('*')):
 if not p.is_file() or not p.stat().st_mode&0o111:continue
 b=p.read_bytes();assert b[:6]==b'\x7fELF\x02\x01',(p,'not ELF')
 ph=struct.unpack_from('<Q',b,32)[0];size,n=struct.unpack_from('<HH',b,54)
 assert size==56
 typ=[struct.unpack_from('<I',b,ph+i*size)[0] for i in range(n)]
 count+=1
 if 2 not in typ and 3 not in typ:continue
 assert 2 in typ and 3 in typ,p
 proc=subprocess.run(['ldd',str(p)],check=True,capture_output=True,text=True)
 assert not any(s in proc.stdout.lower() for s in ['libgtk','libgdk','libpango','libcairo','not found']),(p,proc.stdout)
 dynamic.append(str(p.relative_to(root)))
 print('PASS loader closure',dynamic[-1])
assert dynamic==['examples/ime-native-x11'],dynamic
assert all(not (root/'examples'/name).exists() for name in ['ime-window','ime-native-pane','ime-native-edit'])
print('PASS',count,'active ELF tools/apps; only one dynamic executable; no GTK/Pango/Cairo dependency')
