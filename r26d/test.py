"""Independent strict Unicode oracle and end-to-end native application tests."""
import argparse
import csv
import random
import struct
import subprocess
from pathlib import Path

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--fixtures',type=Path,required=True)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args()
    exe=args.fixtures.resolve()/'textcount'
    rng=random.Random(26004)
    rows=[]
    def check(name, data, oversize=False):
        if oversize:
            expected=(2,b'')
        else:
            try: count=len(data.decode('utf-8','strict'))
            except UnicodeDecodeError: count=-84
            expected=(0,struct.pack('<q',count))
        p=subprocess.run([exe],input=data,capture_output=True,timeout=5)
        assert (p.returncode,p.stdout)==expected and not p.stderr,(name,len(data),p.returncode,p.stdout,p.stderr,expected)
        rows.append((name,len(data),'pass'))
    for item in [b'',b'abc',b'\0',b'\r\n','বাংলা'.encode(),'é'.encode(),'😀'.encode(),'e\u0301'.encode(),'👨‍👩‍👧‍👦'.encode(),b'a\0b']:
        check('known-'+str(len(rows)),item)
    for i in range(256): check('single-'+str(i),bytes([i]))
    for i in [0x7f,0x80,0x7ff,0x800,0xd7ff,0xe000,0xffff,0x10000,0x10ffff]:
        b=chr(i).encode();check('boundary-'+hex(i),b)
        for j in range(1,len(b)): check('truncated-'+hex(i)+'-'+str(j),b[:j])
    invalid=[b'\xc0\x80',b'\xc1\xbf',b'\xe0\x80\x80',b'\xed\xa0\x80',b'\xed\xbf\xbf',b'\xf0\x80\x80\x80',b'\xf4\x90\x80\x80',b'\xf5\x80\x80\x80',b'\xff',b'\xc2\x7f',b'\xe1\x80\xc0',b'\xf1\x80\xbf\x7f']
    for i,b in enumerate(invalid):
        for pref in (b'',b'valid'):
            check('invalid-'+str(i)+'-'+str(len(pref)),pref+b)
    for lead in (0xc2,0xdf,0xe0,0xed,0xef,0xf0,0xf4):
        for second in range(256):
            n=2 if lead<0xe0 else 3 if lead<0xf0 else 4
            check('second-'+str(lead)+'-'+str(second),bytes([lead,second])+b'\x80'*(n-2))
    # Cover every Unicode scalar exactly once in bounded batches.
    buf=bytearray();batch=0;scalar_count=0
    for cp in range(0x110000):
        if 0xd800<=cp<=0xdfff: continue
        b=chr(cp).encode()
        if len(buf)+len(b)>65536:
            check('all-scalars-'+str(batch),bytes(buf));buf.clear();batch+=1
        buf.extend(b);scalar_count+=1
    if buf:check('all-scalars-'+str(batch),bytes(buf))
    assert scalar_count==1112064
    for i in range(300):
        check('random-bytes-'+str(i),rng.randbytes(rng.randrange(0,300)))
        s=[]
        for _ in range(rng.randrange(0,300)):
            cp=rng.randrange(0x110000)
            if not 0xd800<=cp<=0xdfff:s.append(chr(cp))
        check('random-valid-'+str(i),''.join(s).encode())
    for b in (b'a'*65536,'😀'.encode()*16384,b'a'*65535+b'\xc2'):
        check('limit-'+str(len(rows)),b)
    for n in [65537,131072]: 
        # Oversized input may receive EPIPE in parent; communicate handles it.
        check('oversize-'+str(n),b'a'*n,True)
    p=subprocess.run([exe,' unexpected'],input=b'a',capture_output=True,timeout=5)
    assert (p.returncode,p.stdout,p.stderr)==(1,b'',b'')
    rows.append(('extra-argument',1,'pass'))
    # Independently confirm pin rejection and exact native inspector acceptance.
    root=args.root.resolve();req=(args.fixtures/'textcount.pzs').read_bytes()
    p=subprocess.run([root/'r26a/pz-sdk','0'*64],input=req,capture_output=True,timeout=5)
    assert p.returncode==4 and not p.stdout
    rows.append(('wrong-catalog-pin',len(req),'pass'))
    p=subprocess.run([root/'r25g/pz-core','inspect'],input=exe.read_bytes(),capture_output=True,timeout=5)
    assert p.returncode==0 and p.stdout
    rows.append(('core-inspect',exe.stat().st_size,'pass'))
    with args.report.open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['case','input_bytes','result']);w.writerows(rows)
    print(len(rows),'case groups passed; all',scalar_count,'Unicode scalars included')

if __name__=='__main__':main()
