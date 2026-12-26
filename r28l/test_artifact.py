"""Independent external ELF/header, provenance and byte reproducibility checks."""
import csv,hashlib,pathlib,stat,struct,sys
from layout import R,ROOT,SELECTORS,COMMANDS,P,layout
ROWS=[]
def check(n,v):assert v,n;ROWS.append((n,'PASS'))
def main(out):
 p=R/'dbes-control-run';b=p.read_bytes()
 check('literal-layout-rebuild',b==layout())
 check('hex-roundtrip',bytes.fromhex((R/'dbes-control-run.hex').read_text())==b)
 check('executable-file-mode',stat.S_IMODE(p.stat().st_mode)==0o755)
 h=struct.unpack_from('<16sHHIQQQIHHHHHH',b)
 check('elf64-static-executable',h[0][:7]==b'\x7fELF\x02\x01\x01' and h[1:3]==(2,62) and h[5]==64 and h[9:11]==(56,2))
 ph=[struct.unpack_from('<IIQQQQQQ',b,h[5]+56*i) for i in range(h[10])]
 check('single-rx-load-exact-file',ph[0][0:3]==(1,5,0) and ph[0][5:7]==(len(b),len(b)) and ph[0][3]<=h[4]<ph[0][3]+len(b))
 check('nx-stack-no-interpreter-dynamic',ph[1][0:2]==(0x6474e551,6))
 _,_,ds,fs=P.bundle()
 check('exact-all-member-digests',len(fs)==21 and all(bytes.fromhex(x[3]) in b for x in fs.values()))
 check('pinned-manifest-final-stage-names',all(x.encode()+b'\0' in b for x in (P.DEST,P.STAGE,'VERIFIED '+P.MHASH+'\n')))
 check('fixed-48-command-map',len(SELECTORS)==48 and len(COMMANDS)==46 and len({v[0] for v in COMMANDS.values()})==5 and all(x.encode()+b'\0' in b for x in SELECTORS))
 check('three-distinct-external-probes',len({hashlib.sha256(layout(x)).hexdigest() for x in (None,'after-tree','after-tool-seal','after-payload-seal')})==4)
 with out.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','result']);w.writerows(ROWS)
 print(len(ROWS),'artifact groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
