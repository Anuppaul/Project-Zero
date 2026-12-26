"""Independent receipt oracle; no runtime dependencies."""
import hashlib,os,random,struct,subprocess as sp,sys
from pathlib import Path
from publish_test import envelope
def main(exe,report):
 rows=[]
 def case(name,b,want=None,args=()):
  p=sp.run([exe,*args],input=b,capture_output=True,timeout=3)
  assert (p.returncode,p.stdout,p.stderr)==((1,b'',b'') if want is None else (0,want,b'')),(name,p.returncode,p.stdout,p.stderr)
  rows.append(name)
 for mode in ('summary','profile'):
  for n in (1,55,56,63,64,65,127,128,511,512):
   b=bytes(i%256 for i in range(n));case(f'{mode} SHA-256 boundary {n}',envelope(b,mode),b)
  actual=(report/(mode+'-report.receipt')).read_bytes();case('actual Xorg '+mode,actual,(report/(mode+'-report.json')).read_bytes())
 b=envelope(b'example report\n')
 for off,n in [(0,'magic'),(8,'version'),(12,'selector'),(16,'producer status'),(20,'consumer status'),(24,'length'),(28,'reserved'),(32,'producer SHA'),(64,'consumer SHA'),(96,'report SHA'),(128,'raw report')]:
  bad=bytearray(b);bad[off]^=1;case('reject '+n,bytes(bad))
 for n in (0,1,95,96,127,128,len(b)-1):case(f'reject truncated {n}',b[:n])
 case('reject trailing byte',b+b'x');case('reject oversized',envelope(b'x'*513));case('reject zero report',envelope(b''));case('reject extra CLI arg',b,args=('x',))
 # Canonical integrity is not attestation: caller can construct valid envelopes.
 raw=b'caller constructed';case('unkeyed record not authenticated',envelope(raw),raw)
 # Every single-byte bit-flip in a representative record is rejected.
 for i in range(len(b)):
  bad=bytearray(b);bad[i]^=128
  p=sp.run([exe],input=bad,capture_output=True,timeout=3)
  assert (p.returncode,p.stdout,p.stderr)==(1,b'',b''),i
 rows.append('all single-byte high-bit mutations rejected')
 # Native output failure returns 3 and does not terminate via SIGPIPE.
 rd,wr=os.pipe();os.close(rd)
 try:p=sp.run([exe],input=b,stdout=wr,stderr=sp.PIPE,timeout=3);assert p.returncode==3 and not p.stderr
 finally:os.close(wr)
 rows.append('closed output pipe fails with status 3')
 (report/'inspect.txt').write_text('\n'.join(rows)+'\n');print(len(rows),'native receipt inspector groups',flush=True)
if __name__=='__main__':main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
