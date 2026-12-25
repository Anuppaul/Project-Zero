"""External evidence for two real ELF revisions and explicit reverse requests."""
import subprocess as sp,struct
from pathlib import Path
from reference import delta,wire
R=Path(__file__).resolve().parent
def revisions():
 a=(R.parent/'r24b/app/byteaudit-v1').read_bytes();b=(R.parent/'r24b/app/byteaudit-v2').read_bytes()
 yield 'byteaudit',a,b,b'\0\xff\r\n',b'bytes=4\nlf=1\nnul=1\nhigh=1\n',b'bytes=4\nlf=1\nnul=1\nhigh=1\ncr=1\n'
 # Preserve exact original R25-B image; new output message and corresponding syscall length/check.
 a=(R.parent/'r25b/fixtures/all-segments.elf').read_bytes()
 req=bytearray((R.parent/'r25b/fixtures/all-segments.pzl').read_bytes())
 n,r,*_=struct.unpack_from('<6I',req,8);pos=32+16*n+24*r
 code_len=struct.unpack_from('<I',req,32)[0];code=bytes(req[pos:pos+code_len])
 assert code.count(bytes.fromhex('ba04000000'))==1 and code.count(bytes.fromhex('83f804'))==1
 code=code.replace(bytes.fromhex('ba04000000'),bytes.fromhex('ba07000000')).replace(bytes.fromhex('83f804'),bytes.fromhex('83f807'))
 assert req[pos+code_len:pos+code_len+4]==b'BSS\n'
 req[pos:pos+code_len]=code;req[pos+code_len:pos+code_len+4]=b'BSS OK\n'
 struct.pack_into('<II',req,48,7,7);old_payload=struct.unpack_from('<I',req,24)[0];struct.pack_into('<I',req,24,old_payload+3)
 p=sp.run([R.parent/'r25b/pz-link2'],input=req,capture_output=True,timeout=10);assert p.returncode==0 and p.stdout
 yield 'bss-message',a,p.stdout,b'',b'BSS\n',b'BSS OK\n'
if __name__=='__main__':
 for name,a,b,_,_,_ in revisions():
  for suffix,old,new in [('forward',a,b),('reverse',b,a)]:
   (R/'fixtures'/f'{name}-{suffix}.pzp').write_bytes(wire(old,delta(old,new),new))
