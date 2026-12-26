"""External native ELF, source provenance and exact handoff framing checks."""
import csv,hashlib,pathlib,stat,struct,sys
from layout import R,ROOT,P,SOURCES,snapshot_header,layout
import host_launch as L
ROWS=[]
def check(n,v):assert v,n;ROWS.append((n,'PASS'))
def main(output):
 p=R/'dbes-host-overlay-admit';b=p.read_bytes()
 check('literal-rebuild-and-hex',b==layout() and bytes.fromhex((R/(p.name+'.hex')).read_text())==b)
 check('trusted-launcher-gate-pin',len(b)==L.GATE_SIZE==10216 and hashlib.sha256(b).hexdigest()==L.GATE_PIN and stat.S_IMODE(p.stat().st_mode)==0o755)
 h=struct.unpack_from('<16sHHIQQQIHHHHHH',b)
 check('elf64-static-x86-64',h[0][:7]==b'\x7fELF\x02\x01\x01' and h[1:3]==(2,62) and h[5]==64 and h[9:11]==(56,2))
 ph=[struct.unpack_from('<IIQQQQQQ',b,h[5]+56*i) for i in range(h[10])]
 check('single-exact-rx-load-nx-stack',[(x[0],x[1]) for x in ph]==[(1,5),(0x6474e551,6)] and ph[0][5:7]==(len(b),len(b)) and ph[0][3]<=h[4]<ph[0][3]+len(b))
 _,plain,dirs,files=P.bundle()
 check('all-overlay-member-pins',len(files)==13 and len(dirs)==4 and all(bytes.fromhex(x[3]) in b for x in files.values()))
 header=snapshot_header(files)
 check('independent-exact-snapshot-header',len(header)==240 and header==L.HEADER and header in b)
 snapshot=header+b''.join(plain[files[n][0]:files[n][0]+files[n][1]] for n in SOURCES)
 check('independent-exact-snapshot-digest',len(snapshot)==L.SNAPSHOT_SIZE==30144 and L.sha(snapshot)=='a79a8ea368f335d164db21fbca48408173c102978e9b1650776000021afaa23e')
 source=L.parse_snapshot(snapshot)
 check('four-frozen-host-sources',sum(map(len,source.values()))==29904 and all(source[n]==(ROOT/'r28m'/(n+'.py')).read_bytes() for n in source))
 check('distinct-external-probes',len({hashlib.sha256(layout(probe)).digest() for probe in (None,'after-tree','after-first-source','after-snapshot-seal')})==4)
 check('fixed-overlay-domain-and-no-legacy-slot',P.DEST.encode()+b'\0' in b and P.STAGE.encode()+b'\0' in b and b'project-zero-dbes-control-1.1.0-lab.1-linux-x86_64\0' not in b)
 with output.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','result']);w.writerows(ROWS)
 print(len(ROWS),'artifact groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
